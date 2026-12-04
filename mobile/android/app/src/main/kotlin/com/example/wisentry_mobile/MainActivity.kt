package com.example.wisentry_mobile

import android.app.Activity
import android.content.ActivityNotFoundException
import android.content.Intent
import android.net.Uri
import com.google.ar.core.ArCoreApk
import io.flutter.embedding.android.FlutterActivity
import io.flutter.embedding.engine.FlutterEngine
import io.flutter.plugin.common.MethodCall
import io.flutter.plugin.common.MethodChannel

/** Liga a app às partes que só existem em Android: medir com a câmara e abrir o telefone. */
class MainActivity : FlutterActivity() {
    private var measuring: MethodChannel.Result? = null // Quem espera pelas medidas.

    override fun configureFlutterEngine(flutterEngine: FlutterEngine) {
        super.configureFlutterEngine(flutterEngine)
        MethodChannel(flutterEngine.dartExecutor.binaryMessenger, "wisentry/native")
            .setMethodCallHandler(::onCall)
    }

    private fun onCall(call: MethodCall, result: MethodChannel.Result) {
        when (call.method) {
            "measureSupported" -> checkSupport(result)
            "measure" -> measure(call.arguments as String, result)
            "dial" -> dial(call.arguments as String, result)
            else -> result.notImplemented()
        }
    }

    private fun checkSupport(result: MethodChannel.Result) {
        try {
            ArCoreApk.getInstance().checkAvailabilityAsync(this) { result.success(it.isSupported) }
        } catch (_: RuntimeException) {
            result.success(false)
        }
    }

    private fun measure(steps: String, result: MethodChannel.Result) {
        if (measuring != null) {
            result.error("busy", "A medição já está aberta.", null)
            return
        }
        measuring = result
        val intent = Intent(this, MeasureActivity::class.java)
            .putExtra(MeasureActivity.EXTRA_STEPS, steps)
        @Suppress("DEPRECATION")
        startActivityForResult(intent, REQUEST_MEASURE)
    }

    /** Abre o telefone com o número escrito. Só o utilizador faz a chamada. */
    private fun dial(number: String, result: MethodChannel.Result) {
        try {
            startActivity(Intent(Intent.ACTION_DIAL, Uri.fromParts("tel", number, null)))
            result.success(true)
        } catch (_: ActivityNotFoundException) {
            result.success(false)
        }
    }

    @Deprecated("A FlutterActivity ainda usa este método.")
    override fun onActivityResult(requestCode: Int, resultCode: Int, data: Intent?) {
        if (requestCode != REQUEST_MEASURE) {
            @Suppress("DEPRECATION")
            super.onActivityResult(requestCode, resultCode, data)
            return
        }
        val result = measuring ?: return
        measuring = null
        val error = data?.getStringExtra(MeasureActivity.EXTRA_ERROR)
        when {
            resultCode == Activity.RESULT_OK -> result.success(data?.getStringExtra(MeasureActivity.EXTRA_MARKS))
            error != null -> result.error("measure", error, null)
            else -> result.success(null) // O utilizador saiu.
        }
    }

    private companion object {
        const val REQUEST_MEASURE = 7301
    }
}
