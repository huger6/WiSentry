package com.example.wisentry_mobile

import android.app.Activity
import android.app.AlertDialog
import android.content.Context
import android.content.Intent
import android.graphics.Canvas
import android.graphics.Color
import android.graphics.Paint
import android.graphics.Path
import android.graphics.drawable.GradientDrawable
import android.opengl.GLES11Ext
import android.opengl.GLES20
import android.opengl.GLSurfaceView
import android.opengl.Matrix
import android.os.Build
import android.os.Bundle
import android.os.SystemClock
import android.view.Gravity
import android.view.HapticFeedbackConstants
import android.view.View
import android.view.WindowManager
import android.widget.Button
import android.widget.FrameLayout
import android.widget.LinearLayout
import android.widget.TextView
import android.widget.Toast
import android.window.OnBackInvokedCallback
import android.window.OnBackInvokedDispatcher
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
import kotlin.math.asin
import kotlin.math.sqrt
import org.json.JSONArray
import org.json.JSONObject

/**
 * Mede com a câmara (ARCore). Recebe da app uma lista de passos e devolve o que foi marcado em
 * cada um. As contas da sala fazem-se em Dart (room_scan.dart).
 *
 * Tudo é devolvido em metros, a partir de um ponto do chão: y é a altura. Um passo "floor" dá o
 * ponto do chão no centro do ecrã [x, y, z]. Um passo "here" dá o sítio do próprio telemóvel
 * [x, y, z]: encosta-se o telemóvel à coisa a medir. Um passo "ray" dá a linha de visão do centro
 * do ecrã [x, y, z, dx, dy, dz]. Nenhuma imagem é guardada.
 */
class MeasureActivity : Activity(), GLSurfaceView.Renderer {
    private class Step(data: JSONObject) {
        val id: String = data.getString("id")
        val kind: String = data.getString("kind")
        val title: String = data.getString("title")
        val text: String = data.getString("text")
        val again: String = data.optString("again", text) // Texto das marcas seguintes.
        val count: Int = data.optInt("count", 1)
        val optional: Boolean = data.optBoolean("optional", false)
        val line: Boolean = data.optBoolean("line", false) // Liga as marcas e mostra a distância.
        val apart: Float = data.optDouble("apart", 0.0).toFloat() // Distância mínima entre marcas.
    }

    private class Mark(val step: Int, val values: FloatArray)

    /** O que a câmara vê num instante, já nas coordenadas do chão. */
    private class Aim(
        val message: String?, // Porque é que a câmara ainda não serve para medir.
        val ray: FloatArray? = null, // Linha que passa no centro do ecrã.
        val floor: FloatArray? = null, // Ponto do chão no centro do ecrã.
        val floorProblem: String? = null, // Porque é que o centro do ecrã não dá um ponto do chão.
        val here: FloatArray? = null, // Sítio do telemóvel, ou o de há instantes se a imagem falhou.
        val toScreen: FloatArray? = null, // Do chão para o ecrã.
        val planes: List<FloatArray> = emptyList(), // Chão já encontrado, em pontos do ecrã.
    )

    private lateinit var steps: List<Step>
    private lateinit var surface: GLSurfaceView
    private lateinit var overlay: Overlay
    private lateinit var progress: TextView
    private lateinit var title: TextView
    private lateinit var text: TextView
    private lateinit var hint: TextView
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
    @Volatile private var floorAnchor: Anchor? = null // Criado e largado só na thread da câmara.
    @Volatile private var startRequested = false
    @Volatile private var resetRequested = false
    private var lastHere: FloatArray? = null // Thread da câmara: último sítio conhecido do telemóvel.
    private var lastHereAt = 0L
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
        if (Build.VERSION.SDK_INT >= Build.VERSION_CODES.TIRAMISU) {
            onBackInvokedDispatcher.registerOnBackInvokedCallback(
                OnBackInvokedDispatcher.PRIORITY_DEFAULT,
                OnBackInvokedCallback { confirmLeave() },
            )
        }
        showStep()
    }

    /** Voltar atrás por engano não pode deitar fora o que já foi marcado. */
    @Deprecated("Até ao Android 12; depois usa-se o OnBackInvokedDispatcher.")
    override fun onBackPressed() = confirmLeave()

    private fun confirmLeave() {
        if (marks.isEmpty() && step == 0) {
            finish()
            return
        }
        AlertDialog.Builder(this)
            .setTitle("Sair da medição?")
            .setMessage("O que já marcou perde-se.")
            .setPositiveButton("Sair") { _, _ -> finish() }
            .setNegativeButton("Continuar", null)
            .show()
    }

    private fun buildInstructions(): View {
        progress = label(13f, Color.rgb(170, 220, 235))
        title = label(21f, Color.WHITE)
        text = label(16f, Color.WHITE)
        hint = label(15f, Color.rgb(255, 205, 110)).apply {
            setPadding(0, dp(6), 0, 0)
            visibility = View.GONE
        }
        val close = Button(this, null, 0, android.R.style.Widget_Material_Button_Borderless).apply {
            setText("Sair")
            setTextColor(Color.WHITE)
            setOnClickListener { confirmLeave() }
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
            addView(hint)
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
        change(text, if (marksOfStep().isEmpty()) current.text else current.again)
        // As instruções ficam sempre à vista; o que impede de marcar aparece por baixo.
        val problem = blocked()
        change(hint, problem ?: "")
        val hintVisibility = if (problem == null) View.GONE else View.VISIBLE
        if (hint.visibility != hintVisibility) hint.visibility = hintVisibility
        val ready = canMark()
        if (markButton.isEnabled != ready) {
            markButton.isEnabled = ready
            markButton.background = markBackground(ready)
        }
        val skip = if (current.optional) View.VISIBLE else View.INVISIBLE
        if (skipButton.visibility != skip) skipButton.visibility = skip
        val undo = if (marks.isEmpty() && step == 0) View.INVISIBLE else View.VISIBLE
        if (undoButton.visibility != undo) undoButton.visibility = undo
    }

    private fun change(label: TextView, value: String) {
        if (label.text.toString() != value) label.text = value
    }

    private fun markBackground(ready: Boolean) =
        rounded(if (ready) Color.rgb(0, 140, 90) else Color.rgb(90, 100, 105), 20)

    /** Porque é que não se pode marcar agora, em palavras. */
    private fun blocked(): String? {
        val current = steps[step]
        return when (current.kind) {
            // O sítio de há instantes ainda serve: encostado à placa, a câmara pode não ver nada.
            "here" -> if (aim.here != null) null else aim.message
            "floor" -> aim.message ?: aim.floorProblem ?: aim.floor?.let {
                if (farEnough(it)) null else "Afaste-se mais do ponto anterior."
            }
            else -> aim.message
        }
    }

    private fun canMark(): Boolean = when (steps[step].kind) {
        "start" -> aim.message == null
        "here" -> aim.here != null
        "floor" -> aim.message == null && aim.floor?.let { farEnough(it) } == true
        else -> aim.message == null && aim.ray != null
    }

    /** Duas marcas do mesmo passo quase no mesmo sítio não medem nada. */
    private fun farEnough(point: FloatArray): Boolean {
        val apart = steps[step].apart
        return apart <= 0f || marksOfStep().all { distance(it.values, point) >= apart }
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
            "here" -> marks += Mark(step, aim.here!!)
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
        if (marksOfStep().isEmpty()) {
            if (step == 0) return
            step--
            // Os passos opcionais que foram saltados não têm nada para desfazer.
            while (step > 0 && steps[step].optional && marksOfStep().isEmpty()) step--
        }
        if (steps[step].kind == "start") {
            restart()
        } else {
            marksOfStep().lastOrNull()?.let { marks.remove(it) }
            showStep()
        }
    }

    /** Volta ao primeiro passo: as marcas só valem para o ponto do chão em que foram feitas. */
    private fun restart() {
        resetRequested = true // O ponto do chão larga-se na thread da câmara.
        marks.clear()
        step = 0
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
        if (isFinishing) return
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
        } catch (_: RuntimeException) {
            // Uma imagem que falhou (por exemplo, a meio de uma pausa) não pode fechar a app:
            // passa-se à seguinte.
        }
    }

    private fun look(session: Session, frame: Frame): Aim {
        if (resetRequested) {
            resetRequested = false
            floorAnchor?.detach()
            floorAnchor = null
            lastHere = null
        }
        val camera = frame.camera
        val now = SystemClock.elapsedRealtime()
        if (camera.trackingState != TrackingState.TRACKING) {
            startRequested = false
            val recent = lastHere?.takeIf { now - lastHereAt <= HERE_GRACE_MS }
            return Aim(trackingProblem(camera.trackingFailureReason), here = recent)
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
            val planes = floorPlanes(session)
            val shown = screenPolygons(planes)
            val hit = frame.hitTest(width / 2f, height / 2f).firstOrNull {
                val plane = it.trackable as? Plane
                plane != null && plane.type == Plane.Type.HORIZONTAL_UPWARD_FACING &&
                    plane.subsumedBy == null && plane.isPoseInPolygon(it.hitPose)
            }
            if (hit == null) {
                startRequested = false
                return Aim(
                    "Ainda não encontrou o chão aqui. Mova o telemóvel devagar, a apontar para o chão.",
                    planes = shown,
                )
            }
            // Uma mesa ou um sofá também são planos: o chão é o mais baixo, bem abaixo do telemóvel.
            val lowest = planes.minOfOrNull { it.centerPose.ty() } ?: hit.hitPose.ty()
            val drop = pose.ty() - hit.hitPose.ty()
            if (drop < MIN_FLOOR_DROP_M || hit.hitPose.ty() > lowest + FLOOR_TOLERANCE_M) {
                startRequested = false
                return Aim(
                    "Isso parece um móvel. Aponte para o chão, com o telemóvel à altura do peito.",
                    planes = shown,
                )
            }
            if (!startRequested) return Aim(null, planes = shown)
            startRequested = false
            // Preso ao plano do chão, acompanha as correções que o ARCore lhe fizer.
            anchor = (hit.trackable as Plane).createAnchor(Pose.makeTranslation(hit.hitPose.translation))
            floorAnchor = anchor
            runOnUiThread { if (steps[step].kind == "start") nextStep() }
        }
        when (anchor!!.trackingState) {
            TrackingState.STOPPED -> {
                anchor.detach()
                floorAnchor = null
                lastHere = null
                runOnUiThread {
                    Toast.makeText(this, "A câmara perdeu o chão. É preciso começar de novo.", Toast.LENGTH_LONG)
                        .show()
                    restart()
                }
                return Aim("A câmara perdeu o chão.")
            }
            TrackingState.PAUSED -> {
                val recent = lastHere?.takeIf { now - lastHereAt <= HERE_GRACE_MS }
                return Aim("Volte a apontar para onde já esteve, para a câmara se situar.", here = recent)
            }
            else -> Unit
        }

        val toFloor = anchor.pose.inverse()
        val from = toFloor.transformPoint(pose.translation)
        lastHere = from
        lastHereAt = now
        val along = normalized(toFloor.rotateVector(direction))
        var floor: FloatArray? = null
        val floorProblem = when {
            along[1] > -0.05f -> "Aponte mais para baixo, para o chão."
            // Rasante ao chão, um grau de erro na mão dá dezenas de centímetros na medida.
            Math.toDegrees(asin(-along[1].toDouble())) < MIN_DROP_DEG ->
                "Está longe demais para medir bem. Aproxime-se."
            else -> {
                val reach = -from[1] / along[1]
                floor = floatArrayOf(from[0] + along[0] * reach, 0f, from[2] + along[2] * reach)
                null
            }
        }
        val model = FloatArray(16)
        val viewModel = FloatArray(16)
        val toScreen = FloatArray(16)
        anchor.pose.toMatrix(model, 0)
        Matrix.multiplyMM(viewModel, 0, view, 0, model, 0)
        Matrix.multiplyMM(toScreen, 0, projection, 0, viewModel, 0)
        return Aim(null, from + along, floor, floorProblem, from, toScreen)
    }

    private fun trackingProblem(reason: TrackingFailureReason) = when (reason) {
        TrackingFailureReason.INSUFFICIENT_LIGHT -> "Está escuro. Acenda a luz da sala."
        TrackingFailureReason.EXCESSIVE_MOTION -> "Mova o telemóvel mais devagar."
        TrackingFailureReason.INSUFFICIENT_FEATURES ->
            "Aponte para uma zona com mais pormenores, como um tapete ou um móvel."
        else -> "Mova o telemóvel devagar, de um lado para o outro."
    }

    /** Os planos horizontais virados para cima que o ARCore está a seguir. */
    private fun floorPlanes(session: Session): List<Plane> =
        session.getAllTrackables(Plane::class.java).filter {
            it.trackingState == TrackingState.TRACKING && it.subsumedBy == null &&
                it.type == Plane.Type.HORIZONTAL_UPWARD_FACING
        }

    /** O contorno de cada plano no ecrã, para se ver onde a câmara já encontrou o chão. */
    private fun screenPolygons(planes: List<Plane>): List<FloatArray> {
        val viewProjection = FloatArray(16)
        Matrix.multiplyMM(viewProjection, 0, projection, 0, view, 0)
        val clip = FloatArray(4)
        val shown = mutableListOf<FloatArray>()
        for (plane in planes) {
            val polygon = plane.polygon
            polygon.rewind()
            val count = polygon.remaining() / 2
            if (count < 3) continue
            val center = plane.centerPose
            val points = FloatArray(count * 2)
            var visible = true
            for (index in 0 until count) {
                val local = floatArrayOf(polygon.get(), 0f, polygon.get())
                val world = center.transformPoint(local)
                Matrix.multiplyMV(clip, 0, viewProjection, 0, floatArrayOf(world[0], world[1], world[2], 1f), 0)
                if (clip[3] <= 0.05f) {
                    visible = false // Um canto atrás da câmara deformava o desenho.
                    break
                }
                points[2 * index] = (clip[0] / clip[3] + 1) / 2 * width
                points[2 * index + 1] = (1 - clip[1] / clip[3]) / 2 * height
            }
            if (visible) shown += points
        }
        return shown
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
        private val green = Color.rgb(80, 220, 160)
        private val line = Paint(Paint.ANTI_ALIAS_FLAG).apply {
            color = green
            strokeWidth = dp(3).toFloat()
            style = Paint.Style.STROKE
        }
        private val dot = Paint(Paint.ANTI_ALIAS_FLAG).apply { color = green }
        private val aimPaint = Paint(Paint.ANTI_ALIAS_FLAG).apply {
            strokeWidth = dp(3).toFloat()
            style = Paint.Style.STROKE
        }
        private val planeFill = Paint(Paint.ANTI_ALIAS_FLAG).apply {
            color = Color.argb(60, 80, 220, 160)
            style = Paint.Style.FILL
        }
        private val planeEdge = Paint(Paint.ANTI_ALIAS_FLAG).apply {
            color = Color.argb(170, 80, 220, 160)
            strokeWidth = dp(2).toFloat()
            style = Paint.Style.STROKE
        }
        private val write = Paint(Paint.ANTI_ALIAS_FLAG).apply {
            color = Color.WHITE
            textSize = dp(18).toFloat()
            textAlign = Paint.Align.CENTER
            setShadowLayer(8f, 0f, 0f, Color.BLACK)
        }
        private val big = Paint(write).apply { textSize = dp(30).toFloat() }
        private val path = Path()

        override fun onDraw(canvas: Canvas) {
            for (polygon in aim.planes) drawPolygon(canvas, polygon)
            aim.toScreen?.let { drawMarks(canvas, it) }
            val current = steps[step]
            val x = width / 2f
            val y = height / 2f
            if (current.kind == "here") {
                // Não há nada para apontar: mostra-se a altura a que o telemóvel está.
                aim.here?.let { canvas.drawText("Altura: ${metres(it[1])}", x, y, big) }
                return
            }
            // Verde quando já se pode marcar.
            aimPaint.color = if (canMark()) green else Color.WHITE
            canvas.drawCircle(x, y, dp(18).toFloat(), aimPaint)
            canvas.drawCircle(x, y, dp(2).toFloat(), aimPaint)
            val floor = aim.floor
            val last = marksOfStep().lastOrNull()
            if (current.kind == "floor" && current.line && floor != null && last != null) {
                canvas.drawText(metres(distance(floor, last.values)), x, y - dp(30), write)
            }
        }

        private fun drawPolygon(canvas: Canvas, points: FloatArray) {
            path.reset()
            path.moveTo(points[0], points[1])
            for (index in 2 until points.size step 2) path.lineTo(points[index], points[index + 1])
            path.close()
            canvas.drawPath(path, planeFill)
            canvas.drawPath(path, planeEdge)
        }

        private fun drawMarks(canvas: Canvas, toScreen: FloatArray) {
            for ((index, item) in steps.withIndex()) {
                if (item.kind != "floor" && item.kind != "here") continue
                val list = marks.filter { it.step == index }
                for ((position, mark) in list.withIndex()) {
                    if (item.kind == "here") {
                        // Um traço até ao chão ajuda a ver onde fica.
                        val below = floatArrayOf(mark.values[0], 0f, mark.values[2])
                        join(canvas, toScreen, below, mark.values, false)
                    }
                    project(toScreen, mark.values)?.let { canvas.drawCircle(it[0], it[1], dp(7).toFloat(), dot) }
                    if (item.line && position > 0) join(canvas, toScreen, list[position - 1].values, mark.values, true)
                }
            }
            val current = steps[step]
            val last = marksOfStep().lastOrNull()
            val floor = aim.floor
            if (current.kind == "floor" && current.line && last != null && floor != null) {
                join(canvas, toScreen, last.values, floor, false)
            }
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
        /** O raio do centro do ecrã tem de descer pelo menos isto até ao chão. */
        private const val MIN_DROP_DEG = 20.0
        /** Com o telemóvel à altura do peito, uma mesa (0,75 m) fica mais perto do que isto. */
        private const val MIN_FLOOR_DROP_M = 0.9f
        private const val FLOOR_TOLERANCE_M = 0.15f
        /** Encostado a uma placa, a câmara pode deixar de ver: vale o sítio de há pouco. */
        private const val HERE_GRACE_MS = 3000L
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
