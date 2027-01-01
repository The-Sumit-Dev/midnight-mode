# Wispr Flow Keyboard (`InputMethodService`)

Gboard/Samsung-style voice keyboard for Android that binds directly to Wispr Flow's patched `RecognitionService` (`com.wispr.flowapp` / `app.badfella.extension.wisprflow.FlowVoiceInputService`) and commits dictated text via `InputConnection.commitText(...)`.

## Why this replaces the floating overlay
- **No `SYSTEM_ALERT_WINDOW` (overlay) permission**
- **No `AccessibilityService` permission**
- **Tap-to-dictate directly from your keyboard** with live composing preview, RMS mic ring animation, punctuation/space/backspace/enter keys, and a globe button to switch back to Gboard/Samsung Keyboard anytime.

## Prerequisites on Phone
1. Install your patched `WisprFlow.apk` (with `BadFella-Patches` `FlowVoiceInputService` enabled) and sign in.
2. Install `app-debug.apk` built from this project.
3. Open **Wispr Flow Keyboard** -> **1. Grant Microphone Permission** -> **2. Enable Wispr Flow Keyboard** -> **3. Switch to Wispr Flow Keyboard**.

## Building via GitHub Actions
Push this repo (or trigger **Build Wispr Flow Keyboard APK** manually in the **Actions** tab) to automatically build and download `app-debug.apk` from the workflow artifacts.
