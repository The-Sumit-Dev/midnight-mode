package com.wispr.keyboard

import android.Manifest
import android.content.Intent
import android.content.pm.PackageManager
import android.os.Bundle
import android.provider.Settings
import android.view.inputmethod.InputMethodManager
import android.widget.Button
import android.widget.TextView
import androidx.activity.result.contract.ActivityResultContracts
import androidx.appcompat.app.AppCompatActivity
import androidx.core.content.ContextCompat

/**
 * Onboarding & diagnostic activity:
 * 1. Verifies patched Wispr Flow (FlowVoiceInputService) is installed
 * 2. Requests RECORD_AUDIO permission
 * 3. Opens Android Keyboard Settings & Input Method Picker
 */
class SetupActivity : AppCompatActivity() {

    private lateinit var tvWisprStatus: TextView
    private lateinit var tvMicStatus: TextView
    private lateinit var tvImeStatus: TextView

    private val micPermissionLauncher = registerForActivityResult(
        ActivityResultContracts.RequestPermission()
    ) {
        refreshStatus()
    }

    override fun onCreate(savedInstanceState: Bundle?) {
        super.onCreate(savedInstanceState)
        setContentView(R.layout.activity_setup)

        tvWisprStatus = findViewById(R.id.tv_wispr_status)
        tvMicStatus = findViewById(R.id.tv_mic_status)
        tvImeStatus = findViewById(R.id.tv_ime_status)

        findViewById<Button>(R.id.btn_grant_mic).setOnClickListener {
            micPermissionLauncher.launch(Manifest.permission.RECORD_AUDIO)
        }

        findViewById<Button>(R.id.btn_enable_ime).setOnClickListener {
            startActivity(Intent(Settings.ACTION_INPUT_METHOD_SETTINGS))
        }

        findViewById<Button>(R.id.btn_select_ime).setOnClickListener {
            val imm = getSystemService(INPUT_METHOD_SERVICE) as InputMethodManager
            imm.showInputMethodPicker()
        }

        refreshStatus()
    }

    override fun onResume() {
        super.onResume()
        refreshStatus()
    }

    private fun refreshStatus() {
        val wisprReady = FlowVoiceBridge.isWisprRecognitionAvailable(this)
        tvWisprStatus.text = if (wisprReady) {
            "Wispr Flow service: Connected (FlowVoiceInputService)"
        } else {
            "Wispr Flow service: Not found — install patched WisprFlow.apk first"
        }

        val micGranted = ContextCompat.checkSelfPermission(
            this,
            Manifest.permission.RECORD_AUDIO
        ) == PackageManager.PERMISSION_GRANTED
        tvMicStatus.text = if (micGranted) {
            "Microphone permission: Granted"
        } else {
            "Microphone permission: Needed"
        }

        val imm = getSystemService(INPUT_METHOD_SERVICE) as InputMethodManager
        val enabled = imm.enabledInputMethodList.any { it.packageName == packageName }
        tvImeStatus.text = if (enabled) {
            "Keyboard enabled: Yes"
        } else {
            "Keyboard enabled: No — tap Enable Keyboard below"
        }
    }
}
