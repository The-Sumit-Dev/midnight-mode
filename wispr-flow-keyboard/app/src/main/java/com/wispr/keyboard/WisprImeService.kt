package com.wispr.keyboard

import android.Manifest
import android.content.Intent
import android.content.pm.PackageManager
import android.inputmethodservice.InputMethodService
import android.os.Handler
import android.os.Looper
import android.view.KeyEvent
import android.view.MotionEvent
import android.view.View
import android.view.inputmethod.EditorInfo
import android.widget.ImageButton
import android.widget.TextView
import androidx.core.content.ContextCompat

/**
 * Gboard/Samsung-style voice keyboard IME that commits Wispr Flow dictation
 * directly via InputConnection without SYSTEM_ALERT_WINDOW or AccessibilityService.
 */
class WisprImeService : InputMethodService(), FlowVoiceBridge.Callbacks {

    private lateinit var voiceBridge: FlowVoiceBridge
    private val handler = Handler(Looper.getMainLooper())

    private var statusText: TextView? = null
    private var micButton: ImageButton? = null
    private var micRing: View? = null

    private var isRepeatDeleting = false
    private val repeatDeleteRunnable = object : Runnable {
        override fun run() {
            if (!isRepeatDeleting) return
            deleteOneChar()
            handler.postDelayed(this, 60L)
        }
    }

    override fun onCreate() {
        super.onCreate()
        voiceBridge = FlowVoiceBridge(this, this)
    }

    override fun onCreateInputView(): View {
        val root = layoutInflater.inflate(R.layout.keyboard_view, null)
        statusText = root.findViewById(R.id.tv_status)
        micButton = root.findViewById(R.id.btn_mic)
        micRing = root.findViewById(R.id.view_mic_ring)

        micButton?.setOnClickListener { toggleDictation() }

        root.findViewById<View>(R.id.btn_switch_ime).setOnClickListener {
            switchToPreviousInputMethod()
        }

        root.findViewById<View>(R.id.btn_settings).setOnClickListener {
            startActivity(
                Intent(this, SetupActivity::class.java).apply {
                    addFlags(Intent.FLAG_ACTIVITY_NEW_TASK)
                }
            )
        }

        root.findViewById<View>(R.id.btn_comma).setOnClickListener { commitString(", ") }
        root.findViewById<View>(R.id.btn_period).setOnClickListener { commitString(". ") }
        root.findViewById<View>(R.id.btn_space).setOnClickListener { commitString(" ") }
        root.findViewById<View>(R.id.btn_enter).setOnClickListener { sendEnterAction() }

        val backspace = root.findViewById<View>(R.id.btn_backspace)
        backspace.setOnClickListener { deleteOneChar() }
        backspace.setOnTouchListener { _, event ->
            when (event.actionMasked) {
                MotionEvent.ACTION_DOWN -> {
                    isRepeatDeleting = true
                    handler.postDelayed(repeatDeleteRunnable, 350L)
                }
                MotionEvent.ACTION_UP, MotionEvent.ACTION_CANCEL -> {
                    isRepeatDeleting = false
                    handler.removeCallbacks(repeatDeleteRunnable)
                }
            }
            false
        }

        updateIdleUi()
        return root
    }

    override fun onStartInputView(info: EditorInfo?, restarting: Boolean) {
        super.onStartInputView(info, restarting)
        updateIdleUi()
    }

    override fun onFinishInputView(finishingInput: Boolean) {
        super.onFinishInputView(finishingInput)
        voiceBridge.cancel()
        isRepeatDeleting = false
        handler.removeCallbacks(repeatDeleteRunnable)
        updateIdleUi()
    }

    override fun onDestroy() {
        voiceBridge.destroy()
        super.onDestroy()
    }

    private fun toggleDictation() {
        if (ContextCompat.checkSelfPermission(this, Manifest.permission.RECORD_AUDIO)
            != PackageManager.PERMISSION_GRANTED
        ) {
            statusText?.setText(R.string.status_mic_permission_needed)
            startActivity(
                Intent(this, SetupActivity::class.java).apply {
                    addFlags(Intent.FLAG_ACTIVITY_NEW_TASK)
                }
            )
            return
        }

        if (voiceBridge.isListening) {
            statusText?.setText(R.string.status_processing)
            voiceBridge.stopListening()
        } else {
            statusText?.setText(R.string.status_connecting)
            micButton?.isSelected = true
            voiceBridge.startListening()
        }
    }

    private fun commitString(text: String) {
        currentInputConnection?.commitText(text, 1)
    }

    private fun deleteOneChar() {
        val ic = currentInputConnection ?: return
        val selected = ic.getSelectedText(0)
        if (!selected.isNullOrEmpty()) {
            ic.commitText("", 1)
        } else {
            ic.deleteSurroundingText(1, 0)
        }
    }

    private fun sendEnterAction() {
        val ic = currentInputConnection ?: return
        val info = currentInputEditorInfo
        val action = info?.imeOptions?.and(EditorInfo.IME_MASK_ACTION) ?: EditorInfo.IME_ACTION_UNSPECIFIED
        if (action != EditorInfo.IME_ACTION_NONE && action != EditorInfo.IME_ACTION_UNSPECIFIED) {
            ic.performEditorAction(action)
        } else {
            ic.sendKeyEvent(KeyEvent(KeyEvent.ACTION_DOWN, KeyEvent.KEYCODE_ENTER))
            ic.sendKeyEvent(KeyEvent(KeyEvent.ACTION_UP, KeyEvent.KEYCODE_ENTER))
        }
    }

    private fun updateIdleUi() {
        micButton?.isSelected = false
        micRing?.scaleX = 1f
        micRing?.scaleY = 1f
        micRing?.alpha = 0.25f
        statusText?.setText(
            if (FlowVoiceBridge.isWisprRecognitionAvailable(this)) {
                R.string.status_tap_to_speak
            } else {
                R.string.status_wispr_missing
            }
        )
    }

    override fun onReady() {
        statusText?.setText(R.string.status_listening)
    }

    override fun onBeginningOfSpeech() {
        statusText?.setText(R.string.status_listening)
    }

    override fun onRmsChanged(rmsdB: Float) {
        val norm = ((rmsdB + 2f) / 12f).coerceIn(0f, 1f)
        val scale = 1f + norm * 0.35f
        micRing?.scaleX = scale
        micRing?.scaleY = scale
        micRing?.alpha = 0.25f + norm * 0.55f
    }

    override fun onPartialResult(text: String) {
        statusText?.text = text
        currentInputConnection?.setComposingText(text, 1)
    }

    override fun onFinalResult(text: String) {
        val ic = currentInputConnection
        if (ic != null) {
            if (text.isNotEmpty()) {
                val trailingSpace = if (text.endsWith(" ")) "" else " "
                ic.commitText(text + trailingSpace, 1)
            } else {
                ic.finishComposingText()
            }
        }
        updateIdleUi()
    }

    override fun onError(message: String) {
        currentInputConnection?.finishComposingText()
        micButton?.isSelected = false
        micRing?.scaleX = 1f
        micRing?.scaleY = 1f
        statusText?.text = message
    }
}
