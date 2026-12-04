package com.example.wisentry_mobile

import android.app.Activity
import android.content.Context
import android.content.Intent
import android.graphics.Canvas
import android.graphics.Color
import android.graphics.Paint
import android.graphics.drawable.GradientDrawable
import android.opengl.GLES11Ext
import android.opengl.GLES20
import android.opengl.GLSurfaceView
import android.opengl.Matrix
import android.os.Bundle
import android.view.Gravity
import android.view.HapticFeedbackConstants
import android.view.View
import android.view.WindowManager
import android.widget.Button
import android.widget.FrameLayout
import android.widget.LinearLayout
import android.widget.TextView
import com.google.ar.core.Anchor
import com.google.ar.core.ArCoreApk
import com.google.ar.core.Config
import com.google.ar.core.Coordinates2d
import com.google.ar.core.Frame
import com.google.ar.core.Plane
import com.google.ar.core.Pose
import com.google.ar.core.Session
import com.google.ar.core.TrackingFailureReason
import com.google.ar.core.TrackingState
import com.google.ar.core.exceptions.CameraNotAvailableException
import com.google.ar.core.exceptions.FatalException
import com.google.ar.core.exceptions.UnavailableException
import java.nio.ByteBuffer
import java.nio.ByteOrder
import java.nio.FloatBuffer
import java.util.Locale
import javax.microedition.khronos.egl.EGLConfig
import javax.microedition.khronos.opengles.GL10
import kotlin.math.acos
import kotlin.math.sqrt
import org.json.JSONArray
import org.json.JSONObject

/**
 * Mede com a câmara (ARCore). Recebe da app uma lista de passos e devolve o que foi marcado em
 * cada um. As contas da sala fazem-se em Dart (room_scan.dart).
 *
 * Tudo é devolvido em metros, a partir de um ponto do chão: y é a altura. Um passo "floor" dá
 * pontos do chão [x, y, z]. Um passo "ray" dá linhas de visão [x, y, z, dx, dy, dz]: com duas,
 * de sítios diferentes, sabe-se onde está a coisa apontada. Nenhuma imagem é guardada.
 */
class MeasureActivity : Activity(), GLSurfaceView.Renderer {
    private class Step(data: JSONObject) {
        val id: String = data.getString("id")
        val kind: String = data.getString("kind")
        val title: String = data.getString("title")
        val text: String = data.getString("text")
        val again: String = data.optString("again", text) // Texto da segunda marca.
        val count: Int = data.optInt("count", 1)
        val optional: Boolean = data.optBoolean("optional", false)
        val outline: Boolean = data.optBoolean("outline", false) // Liga-se ao ponto anterior.
    }

    private class Mark(val step: Int, val values: FloatArray)

    /** O que a câmara vê num instante, já nas coordenadas do chão. */
    private class Aim(
        val message: String?, // Porque é que ainda não se pode marcar.
        val ray: FloatArray? = null,
        val floor: FloatArray? = null, // Ponto do chão para onde se aponta.
        val toScreen: FloatArray? = null, // Do chão para o ecrã.
    )

    private lateinit var steps: List<Step>
    private lateinit var surface: GLSurfaceView
    private lateinit var overlay: Overlay
    private lateinit var progress: TextView
    private lateinit var title: TextView
    private lateinit var text: TextView
    private lateinit var markButton: Button
    private lateinit var undoButton: Button
    private lateinit var skipButton: Button

    private val marks = mutableListOf<Mark>() // Só na thread da interface.
    private var step = 0
    private var aim = Aim("A preparar a câmara…")

    private var session: Session? = null
    private var installRequested = false
    private val background = CameraBackground()
    private var width = 1
    private var height = 1
    private var geometryChanged = false
    @Volatile private var floorAnchor: Anchor? = null
    @Volatile private var startRequested = false
    private val view = FloatArray(16)
    private val projection = FloatArray(16)

    // ---------------------------------------------------------------------------------------
    // Ecrã
    // ---------------------------------------------------------------------------------------

    override fun onCreate(savedInstanceState: Bundle?) {
        super.onCreate(savedInstanceState)
        window.addFlags(WindowManager.LayoutParams.FLAG_KEEP_SCREEN_ON)
        val data = JSONArray(intent.getStringExtra(EXTRA_STEPS) ?: "[]")
        steps = List(data.length()) { Step(data.getJSONObject(it)) }
        if (steps.isEmpty()) {
            finish()
            return
        }

        surface = GLSurfaceView(this).apply {
            preserveEGLContextOnPause = true
            setEGLContextClientVersion(2)
            setEGLConfigChooser(8, 8, 8, 8, 16, 0)
            setRenderer(this@MeasureActivity)
            renderMode = GLSurfaceView.RENDERMODE_CONTINUOUSLY
        }
        overlay = Overlay(this)
        val root = FrameLayout(this)
        root.addView(surface, match())
        root.addView(overlay, match())
        root.addView(buildInstructions(), FrameLayout.LayoutParams(MATCH, WRAP, Gravity.TOP))
        root.addView(buildButtons(), FrameLayout.LayoutParams(MATCH, WRAP, Gravity.BOTTOM))
        // As barras do sistema não podem tapar os textos nem os botões.
        root.fitsSystemWindows = true
        setContentView(root)
        showStep()
    }

    private fun buildInstructions(): View {
        progress = label(13f, Color.rgb(170, 220, 235))
        title = label(21f, Color.WHITE)
        text = label(16f, Color.WHITE)
        val close = Button(this, null, 0, android.R.style.Widget_Material_Button_Borderless).apply {
            setText("Sair")
            setTextColor(Color.WHITE)
            setOnClickListener { finish() }
        }
        val top = LinearLayout(this).apply {
            gravity = Gravity.CENTER_VERTICAL
            addView(progress, LinearLayout.LayoutParams(0, WRAP, 1f))
            addView(close, LinearLayout.LayoutParams(WRAP, WRAP))
        }
        return LinearLayout(this).apply {
            orientation = LinearLayout.VERTICAL
            this.background = rounded(Color.argb(215, 12, 28, 36), 20)
            setPadding(dp(18), dp(6), dp(10), dp(16))
            addView(top)
            addView(title)
            addView(text)
            layoutParams = FrameLayout.LayoutParams(MATCH, WRAP)
        }.let { panel ->
            FrameLayout(this).apply {
                setPadding(dp(12), dp(12), dp(12), 0)
                addView(panel)
            }
        }
    }

    private fun buildButtons(): View {
        undoButton = plainButton("Desfazer") { undo() }
        skipButton = plainButton("Saltar") { nextStep() }
        markButton = Button(this).apply {
            setText("Marcar")
            textSize = 20f
            isAllCaps = false
            setTextColor(Color.WHITE)
            minHeight = dp(64)
            isEnabled = false
            this.background = markBackground(false)
            setOnClickListener { mark() }
        }
        return LinearLayout(this).apply {
            gravity = Gravity.CENTER_VERTICAL
            setPadding(dp(12), dp(12), dp(12), dp(20))
            addView(undoButton, LinearLayout.LayoutParams(0, WRAP, 1f))
            addView(markButton, LinearLayout.LayoutParams(0, WRAP, 1.6f))
            addView(skipButton, LinearLayout.LayoutParams(0, WRAP, 1f))
        }
    }

    private fun plainButton(name: String, action: () -> Unit) =
        Button(this, null, 0, android.R.style.Widget_Material_Button_Borderless).apply {
            setText(name)
            textSize = 16f
            isAllCaps = false
            setTextColor(Color.WHITE)
            setShadowLayer(6f, 0f, 0f, Color.BLACK)
            setOnClickListener { action() }
        }

    private fun label(size: Float, color: Int) = TextView(this).apply {
        textSize = size
        setTextColor(color)
    }

    private fun rounded(color: Int, radius: Int) = GradientDrawable().apply {
        setColor(color)
        cornerRadius = dp(radius).toFloat()
    }

    private fun dp(value: Int) = (value * resources.displayMetrics.density).toInt()

    private fun match() = FrameLayout.LayoutParams(MATCH, MATCH)

    // ---------------------------------------------------------------------------------------
    // Passos
    // ---------------------------------------------------------------------------------------

    private fun marksOfStep() = marks.filter { it.step == step }

    private fun showStep() {
        val current = steps[step]
        // Corre em cada imagem da câmara: só mexe no que mudou.
        change(progress, "Passo ${step + 1} de ${steps.size}")
        change(title, current.title)
        change(text, blocked() ?: if (marksOfStep().isEmpty()) current.text else current.again)
        val ready = canMark()
        if (markButton.isEnabled != ready) {
            markButton.isEnabled = ready
            markButton.background = markBackground(ready)
        }
        skipButton.visibility = if (current.optional) View.VISIBLE else View.INVISIBLE
        undoButton.visibility = if (marks.isEmpty() && step == 0) View.INVISIBLE else View.VISIBLE
    }

    private fun change(label: TextView, value: String) {
        if (label.text.toString() != value) label.text = value
    }

    private fun markBackground(ready: Boolean) =
        rounded(if (ready) Color.rgb(0, 140, 90) else Color.rgb(90, 100, 105), 20)

    /** Porque é que não se pode marcar agora, em palavras. */
    private fun blocked(): String? {
        aim.message?.let { return it }
        val current = steps[step]
        val first = marksOfStep().firstOrNull()
        if (current.kind == "ray" && first != null && !movedEnough(first.values, aim.ray)) return current.again
        return null
    }

    private fun canMark(): Boolean {
        if (aim.message != null) return false
        val current = steps[step]
        return when (current.kind) {
            "start" -> true
            "floor" -> aim.floor != null
            else -> {
                val first = marksOfStep().firstOrNull()
                aim.ray != null && (first == null || movedEnough(first.values, aim.ray))
            }
        }
    }

    /** Duas linhas quase iguais não dizem a distância. */
    private fun movedEnough(first: FloatArray, second: FloatArray?): Boolean {
        if (second == null) return false
        val moved = distance(first, second)
        var cosine = 0f
        for (axis in 3..5) cosine += first[axis] * second[axis]
        val angle = Math.toDegrees(acos(cosine.coerceIn(-1f, 1f).toDouble()))
        return moved >= MIN_MOVE_M && angle >= MIN_ANGLE_DEG
    }

    private fun mark() {
        if (!canMark()) return
        overlay.performHapticFeedback(HapticFeedbackConstants.VIRTUAL_KEY)
        val current = steps[step]
        when (current.kind) {
            "start" -> {
                startRequested = true // O ponto do chão cria-se na thread da câmara.
                return
            }
            "floor" -> marks += Mark(step, aim.floor!!)
            else -> marks += Mark(step, aim.ray!!)
        }
        if (marksOfStep().size >= current.count) nextStep() else showStep()
    }

    private fun nextStep() {
        // Um passo saltado a meio não conta.
        if (marksOfStep().size < steps[step].count) marks.removeAll { it.step == step }
        if (step + 1 < steps.size) {
            step++
            showStep()
        } else {
            finishWithMarks()
        }
    }

    private fun undo() {
        if (marksOfStep().isEmpty() && step > 0) step--
        if (steps[step].kind == "start") {
            floorAnchor?.detach()
            floorAnchor = null
            marks.clear()
        } else {
            marksOfStep().lastOrNull()?.let { marks.remove(it) }
        }
        showStep()
    }

    private fun finishWithMarks() {
        val result = JSONObject()
        for ((index, item) in steps.withIndex()) {
            val list = JSONArray()
            for (mark in marks.filter { it.step == index }) {
                list.put(JSONArray().also { values -> mark.values.forEach { values.put(it.toDouble()) } })
            }
            if (list.length() > 0) result.put(item.id, list)
        }
        setResult(RESULT_OK, Intent().putExtra(EXTRA_MARKS, result.toString()))
        finish()
    }

    private fun fail(message: String) {
        setResult(RESULT_CANCELED, Intent().putExtra(EXTRA_ERROR, message))
        finish()
    }

    // ---------------------------------------------------------------------------------------
    // Câmara
    // ---------------------------------------------------------------------------------------

    override fun onResume() {
        super.onResume()
        if (isFinishing) return
        try {
            if (session == null) {
                val status = ArCoreApk.getInstance().requestInstall(this, !installRequested)
                if (status == ArCoreApk.InstallStatus.INSTALL_REQUESTED) {
                    installRequested = true // Volta aqui depois de instalar.
                    return
                }
                session = Session(this).also { created ->
                    created.configure(
                        Config(created).apply {
                            planeFindingMode = Config.PlaneFindingMode.HORIZONTAL
                            lightEstimationMode = Config.LightEstimationMode.DISABLED
                            focusMode = Config.FocusMode.AUTO
                            updateMode = Config.UpdateMode.LATEST_CAMERA_IMAGE
                        },
                    )
                }
            }
            session!!.resume()
        } catch (_: CameraNotAvailableException) {
            fail("A câmara está a ser usada por outra app.")
            return
        } catch (_: UnavailableException) {
            fail("Este telemóvel não tem os Serviços Google Play para RA.")
            return
        } catch (_: SecurityException) {
            fail("A app não tem permissão para usar a câmara.")
            return
        } catch (_: FatalException) {
            fail("Não foi possível abrir a medição com a câmara.")
            return
        }
        surface.onResume()
    }

    override fun onPause() {
        super.onPause()
        if (session == null) return
        // Primeiro a superfície: ela usa a sessão enquanto desenha.
        surface.onPause()
        session?.pause()
    }

    override fun onDestroy() {
        session?.close()
        session = null
        super.onDestroy()
    }

    override fun onSurfaceCreated(gl: GL10?, config: EGLConfig?) {
        GLES20.glClearColor(0f, 0f, 0f, 1f)
        background.create()
    }

    override fun onSurfaceChanged(gl: GL10?, width: Int, height: Int) {
        GLES20.glViewport(0, 0, width, height)
        this.width = width
        this.height = height
        geometryChanged = true
    }

    override fun onDrawFrame(gl: GL10?) {
        GLES20.glClear(GLES20.GL_COLOR_BUFFER_BIT or GLES20.GL_DEPTH_BUFFER_BIT)
        val session = session ?: return
        try {
            if (geometryChanged) {
                geometryChanged = false
                @Suppress("DEPRECATION")
                session.setDisplayGeometry(windowManager.defaultDisplay.rotation, width, height)
            }
            session.setCameraTextureName(background.texture)
            val frame = session.update()
            background.draw(frame)
            val seen = look(session, frame)
            runOnUiThread { show(seen) }
        } catch (_: CameraNotAvailableException) {
            runOnUiThread { fail("A câmara deixou de estar disponível.") }
        } catch (_: FatalException) {
            runOnUiThread { fail("A medição parou por um erro da câmara.") }
        }
    }

    private fun look(session: Session, frame: Frame): Aim {
        val camera = frame.camera
        if (camera.trackingState != TrackingState.TRACKING) {
            startRequested = false
            return Aim(
                when (camera.trackingFailureReason) {
                    TrackingFailureReason.INSUFFICIENT_LIGHT -> "Está escuro. Acenda a luz da sala."
                    TrackingFailureReason.EXCESSIVE_MOTION -> "Mova o telemóvel mais devagar."
                    TrackingFailureReason.INSUFFICIENT_FEATURES ->
                        "Aponte para uma zona com mais pormenores, como um tapete ou um móvel."
                    else -> "Mova o telemóvel devagar, de um lado para o outro."
                },
            )
        }
        camera.getViewMatrix(view, 0)
        camera.getProjectionMatrix(projection, 0, 0.05f, 50f)
        // A linha que passa no meio do ecrã.
        val pose = camera.displayOrientedPose
        val direction = pose.rotateVector(
            floatArrayOf(projection[8] / projection[0], projection[9] / projection[5], -1f),
        )

        var anchor = floorAnchor
        if (anchor == null) {
            val hit = frame.hitTest(width / 2f, height / 2f).firstOrNull {
                val plane = it.trackable as? Plane
                plane != null && plane.type == Plane.Type.HORIZONTAL_UPWARD_FACING &&
                    plane.isPoseInPolygon(it.hitPose)
            }
            if (hit == null) {
                startRequested = false
                return Aim("Aponte para o chão, a uns 2 metros, e mova o telemóvel devagar.")
            }
            if (!startRequested) return Aim(null)
            startRequested = false
            anchor = session.createAnchor(Pose.makeTranslation(hit.hitPose.translation))
            floorAnchor = anchor
            runOnUiThread { if (steps[step].kind == "start") nextStep() }
        }
        if (anchor!!.trackingState != TrackingState.TRACKING) {
            return Aim("Volte a apontar para o chão onde começou.")
        }

        val toFloor = anchor.pose.inverse()
        val from = toFloor.transformPoint(pose.translation)
        val along = normalized(toFloor.rotateVector(direction))
        var floor: FloatArray? = null
        if (along[1] < -0.05f) {
            val reach = -from[1] / along[1]
            if (reach in 0.2f..MAX_REACH_M) {
                floor = floatArrayOf(from[0] + along[0] * reach, 0f, from[2] + along[2] * reach)
            }
        }
        val model = FloatArray(16)
        val viewModel = FloatArray(16)
        val toScreen = FloatArray(16)
        anchor.pose.toMatrix(model, 0)
        Matrix.multiplyMM(viewModel, 0, view, 0, model, 0)
        Matrix.multiplyMM(toScreen, 0, projection, 0, viewModel, 0)
        return Aim(null, from + along, floor, toScreen)
    }

    private fun show(seen: Aim) {
        if (isFinishing) return
        aim = seen
        showStep()
        overlay.invalidate()
    }

    private fun normalized(vector: FloatArray): FloatArray {
        val length = sqrt(vector[0] * vector[0] + vector[1] * vector[1] + vector[2] * vector[2])
        return FloatArray(3) { vector[it] / length }
    }

    private fun distance(a: FloatArray, b: FloatArray): Float {
        var sum = 0f
        for (axis in 0..2) sum += (a[axis] - b[axis]) * (a[axis] - b[axis])
        return sqrt(sum)
    }

    // ---------------------------------------------------------------------------------------
    // Desenho por cima da câmara
    // ---------------------------------------------------------------------------------------

    private inner class Overlay(context: Context) : View(context) {
        private val line = Paint(Paint.ANTI_ALIAS_FLAG).apply {
            color = Color.rgb(80, 220, 160)
            strokeWidth = dp(3).toFloat()
            style = Paint.Style.STROKE
        }
        private val dot = Paint(Paint.ANTI_ALIAS_FLAG).apply { color = Color.rgb(80, 220, 160) }
        private val aimPaint = Paint(Paint.ANTI_ALIAS_FLAG).apply {
            strokeWidth = dp(3).toFloat()
            style = Paint.Style.STROKE
        }
        private val write = Paint(Paint.ANTI_ALIAS_FLAG).apply {
            color = Color.WHITE
            textSize = dp(18).toFloat()
            textAlign = Paint.Align.CENTER
            setShadowLayer(8f, 0f, 0f, Color.BLACK)
        }

        override fun onDraw(canvas: Canvas) {
            val toScreen = aim.toScreen
            if (toScreen != null) drawMarks(canvas, toScreen)
            // Verde quando já se pode marcar.
            aimPaint.color = if (canMark()) Color.rgb(80, 220, 160) else Color.WHITE
            val x = width / 2f
            val y = height / 2f
            canvas.drawCircle(x, y, dp(18).toFloat(), aimPaint)
            canvas.drawCircle(x, y, dp(2).toFloat(), aimPaint)
            val floor = aim.floor
            val last = marks.lastOrNull { steps[it.step].kind == "floor" }
            if (floor != null && last != null && steps[step].outline) {
                canvas.drawText(metres(distance(floor, last.values)), x, y - dp(30), write)
            }
        }

        private fun drawMarks(canvas: Canvas, toScreen: FloatArray) {
            val floorMarks = marks.filter { steps[it.step].kind == "floor" }
            for ((index, mark) in floorMarks.withIndex()) {
                val here = project(toScreen, mark.values)
                val before = floorMarks.getOrNull(index - 1)
                if (before != null && steps[mark.step].outline) join(canvas, toScreen, before.values, mark.values, true)
                if (here != null) canvas.drawCircle(here[0], here[1], dp(7).toFloat(), dot)
            }
            val corners = floorMarks.filter { steps[it.step].outline }
            if (corners.isNotEmpty() && corners.size == steps.count { it.outline }) {
                join(canvas, toScreen, corners.last().values, corners.first().values, true)
            }
            val last = floorMarks.lastOrNull()
            val floor = aim.floor
            if (last != null && floor != null && steps[step].outline) join(canvas, toScreen, last.values, floor, false)
        }

        private fun join(canvas: Canvas, toScreen: FloatArray, a: FloatArray, b: FloatArray, label: Boolean) {
            val start = project(toScreen, a) ?: return
            val end = project(toScreen, b) ?: return
            canvas.drawLine(start[0], start[1], end[0], end[1], line)
            if (label) {
                canvas.drawText(metres(distance(a, b)), (start[0] + end[0]) / 2, (start[1] + end[1]) / 2, write)
            }
        }

        /** Ponto do ecrã, ou nulo quando está atrás da câmara. */
        private fun project(toScreen: FloatArray, point: FloatArray): FloatArray? {
            val clip = FloatArray(4)
            Matrix.multiplyMV(clip, 0, toScreen, 0, floatArrayOf(point[0], point[1], point[2], 1f), 0)
            if (clip[3] <= 0.05f) return null
            return floatArrayOf(
                (clip[0] / clip[3] + 1) / 2 * width,
                (1 - clip[1] / clip[3]) / 2 * height,
            )
        }

        private fun metres(value: Float) = String.format(Locale("pt", "PT"), "%.2f m", value)
    }

    companion object {
        const val EXTRA_STEPS = "steps"
        const val EXTRA_MARKS = "marks"
        const val EXTRA_ERROR = "error"
        private const val MIN_MOVE_M = 0.4f
        private const val MIN_ANGLE_DEG = 8.0
        private const val MAX_REACH_M = 20f
        private const val MATCH = FrameLayout.LayoutParams.MATCH_PARENT
        private const val WRAP = FrameLayout.LayoutParams.WRAP_CONTENT
    }
}

/** Desenha a imagem da câmara no fundo do ecrã. */
private class CameraBackground {
    var texture = 0
        private set
    private var program = 0
    private val screen = buffer(floatArrayOf(-1f, -1f, 1f, -1f, -1f, 1f, 1f, 1f))
    private val image = buffer(FloatArray(8))

    fun create() {
        val ids = IntArray(1)
        GLES20.glGenTextures(1, ids, 0)
        texture = ids[0]
        val target = GLES11Ext.GL_TEXTURE_EXTERNAL_OES
        GLES20.glBindTexture(target, texture)
        GLES20.glTexParameteri(target, GLES20.GL_TEXTURE_WRAP_S, GLES20.GL_CLAMP_TO_EDGE)
        GLES20.glTexParameteri(target, GLES20.GL_TEXTURE_WRAP_T, GLES20.GL_CLAMP_TO_EDGE)
        GLES20.glTexParameteri(target, GLES20.GL_TEXTURE_MIN_FILTER, GLES20.GL_LINEAR)
        GLES20.glTexParameteri(target, GLES20.GL_TEXTURE_MAG_FILTER, GLES20.GL_LINEAR)
        program = GLES20.glCreateProgram()
        GLES20.glAttachShader(program, shader(GLES20.GL_VERTEX_SHADER, VERTEX))
        GLES20.glAttachShader(program, shader(GLES20.GL_FRAGMENT_SHADER, FRAGMENT))
        GLES20.glLinkProgram(program)
    }

    fun draw(frame: Frame) {
        if (frame.hasDisplayGeometryChanged()) {
            screen.rewind()
            image.rewind()
            frame.transformCoordinates2d(
                Coordinates2d.OPENGL_NORMALIZED_DEVICE_COORDINATES,
                screen,
                Coordinates2d.TEXTURE_NORMALIZED,
                image,
            )
        }
        if (frame.timestamp == 0L) return // Ainda não há imagem.
        GLES20.glDisable(GLES20.GL_DEPTH_TEST)
        GLES20.glDepthMask(false)
        GLES20.glActiveTexture(GLES20.GL_TEXTURE0)
        GLES20.glBindTexture(GLES11Ext.GL_TEXTURE_EXTERNAL_OES, texture)
        GLES20.glUseProgram(program)
        val position = GLES20.glGetAttribLocation(program, "position")
        val coordinate = GLES20.glGetAttribLocation(program, "coordinate")
        screen.rewind()
        image.rewind()
        GLES20.glVertexAttribPointer(position, 2, GLES20.GL_FLOAT, false, 0, screen)
        GLES20.glVertexAttribPointer(coordinate, 2, GLES20.GL_FLOAT, false, 0, image)
        GLES20.glEnableVertexAttribArray(position)
        GLES20.glEnableVertexAttribArray(coordinate)
        GLES20.glDrawArrays(GLES20.GL_TRIANGLE_STRIP, 0, 4)
        GLES20.glDisableVertexAttribArray(position)
        GLES20.glDisableVertexAttribArray(coordinate)
        GLES20.glDepthMask(true)
    }

    private fun shader(type: Int, source: String): Int {
        val id = GLES20.glCreateShader(type)
        GLES20.glShaderSource(id, source)
        GLES20.glCompileShader(id)
        return id
    }

    private fun buffer(values: FloatArray): FloatBuffer =
        ByteBuffer.allocateDirect(values.size * 4).order(ByteOrder.nativeOrder()).asFloatBuffer().apply {
            put(values)
            rewind()
        }

    private companion object {
        const val VERTEX = """
            attribute vec4 position;
            attribute vec2 coordinate;
            varying vec2 at;
            void main() {
                gl_Position = position;
                at = coordinate;
            }
        """
        const val FRAGMENT = """
            #extension GL_OES_EGL_image_external : require
            precision mediump float;
            varying vec2 at;
            uniform samplerExternalOES image;
            void main() {
                gl_FragColor = texture2D(image, at);
            }
        """
    }
}
