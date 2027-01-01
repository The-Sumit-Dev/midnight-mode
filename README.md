# Wispr Flow — Voice Capsule Keyboard (Personal IME Build)

A compact, gesture-driven **voice-only Android IME (keyboard)** built as a standalone `classes7.dex` layer for personal use. It replaces the floating overlay workflow with a clean capsule keyboard you switch to from your main keyboard (e.g. PixelBoard / Gboard).

> **Download latest APK:** [v2.9.1-voice-capsule](https://github.com/The-Sumit-Dev/midnight-mode/releases/download/v2.9.1-voice-capsule/WisprFlow-VoiceCapsule.apk) · [Release Page](https://github.com/The-Sumit-Dev/midnight-mode/releases/tag/v2.9.1-voice-capsule)

> **Scope:** This repository contains only the custom Voice Capsule keyboard source code, UI previews, and build instructions. It does **not** include any licensing bypasses, word-limit removals, or Pro-status unlock patches.

---

## Features

- **No floating overlay required** — works as a standard Android Input Method (`com.wispr.keyboard.WisprKeyboardImeService`).
- **Adaptive Dark & Light theme** — pure black outer tray + charcoal capsule in Dark Mode; pure white outer tray + pure black capsule in Light Mode.
- **Rounded top tray corners** (`24dp` top-left/top-right, `0dp` bottom) with transparent window corners and no outer border.
- **Comfortable capsule width** — `24dp` left/right margins (`58dp` height) so horizontal drags don't fight Android's edge back-gesture.
- **Idle `"Tap to speak!"` label** — centered in idle state; swaps to live audio-reactive equalizer bars while listening/processing.
- **Gboard Rambler-style shader** — AGSL `RuntimeShader` diamond-halftone wave animation responding to real-time microphone amplitude.
- **Hold-to-talk & tap-to-toggle** — no auto-start on open. Short tap toggles hands-free; hold ≥ `280ms` talks and release stops.
- **Right button cycle** — `Mic → Stop → Spinner → Undo → Redo → Mic`, with auto-reset when switching fields or after sending.
- **Physical vibration haptics** — `VibrationEffect.createOneShot` / `createWaveform` with `VibrationAttributes.USAGE_TOUCH` (API 33+).
- **Full gesture suite:**
  - **Swipe left** — delete 1 word immediately (with haptic & compact badge).
  - **Continuous drag left** — delete words one-by-one every `26dp`.
  - **Reverse drag / swipe right** — restore words deleted in the *current* session only (stack clears on new dictation, send, undo/redo, field change, or empty field).
  - **Swipe up** — smart editor action (`Search`, `Send`, `Go`, `Done`, `Next`, `Enter`).
  - **Swipe down** — switch back to the previous keyboard (falls back to the IME picker if no previous IME is recorded).

---

## Screenshots (Android 13 Emulator Verification)

| Dark Mode | Light Mode | Swipe Left (Delete) |
| :---: | :---: | :---: |
| ![Dark Mode](docs/screenshots/01_dark_mode.jpg) | ![Light Mode](docs/screenshots/02_light_mode.jpg) | ![Swipe Left Delete](docs/screenshots/03_swipe_left_delete.jpg) |

| Continuous Drag Left | Swipe Right (Restore) | Swipe Up (Send) | Swipe Down (Switch IME) |
| :---: | :---: | :---: | :---: |
| ![Drag Left Delete All](docs/screenshots/04_drag_left_delete_all.jpg) | ![Swipe Right Restore](docs/screenshots/05_swipe_right_restore.jpg) | ![Swipe Up Send](docs/screenshots/06_swipe_up_send.jpg) | ![Swipe Down Switch IME](docs/screenshots/07_swipe_down_switch_ime.jpg) |

*(Screenshots above are from emulator verification right before the final border removal, `"Tap to speak!"` idle label, and `24dp` margin update.)*

---

## Repository Structure

```text
voice-capsule-src/com/wispr/keyboard/
├── WisprKeyboardImeService.java   # Capsule UI, AGSL wave shader, gestures, IME lifecycle
├── FlowVoiceBridge.java           # SpeechRecognizer / FlowVoiceInputService bridge
├── PremiumHaptics.java            # VibrationEffect one-shot & waveform tactile feedback
└── KeyboardSetupHelper.java       # Post-onboarding keyboard setup prompt helper
docs/screenshots/                  # Verified Android 13 emulator screenshots
```

---

## How It Hooks Into `classes4.dex`

The compiled `classes7.dex` exposes three static hooks expected by the APK's existing `classes4.dex`:

| Caller in `classes4.dex` | Target in `classes7.dex` | Purpose |
| --- | --- | --- |
| Post-onboarding flow | `KeyboardSetupHelper.maybePrompt(Landroid/content/Context;)V` | Prompts the user to enable/select the IME |
| `FlowService.insertTextViaAccessibility` | `WisprKeyboardImeService.commitWisprTranscript(String)Z` | Commits transcribed text directly into the active input field |
| `VoiceRecorder.meterValue([BI)F` | `WisprKeyboardImeService.onWisprAudioLevel(F)V` | Drives the real-time voice-reactive equalizer & shader |

---

## How to Build & Repack `classes7.dex`

### Prerequisites
- JDK 17+ (`javac`, `keytool`)
- Android SDK `platforms;android-35` and `build-tools;35.0.0` (`d8`, `zipalign`, `apksigner`, `dexdump`)
- Python 3
- A base Wispr Flow APK that already contains `classes4.dex` with the three hook call sites above

### Build Steps

```bash
export SDK=/path/to/android-sdk
export ANDROID_JAR="$SDK/platforms/android-35/android.jar"
export BT="$SDK/build-tools/35.0.0"
export BUILD=/tmp/voice-capsule-build
export APK_IN=/path/to/WisprFlow-VoiceCapsule.apk

rm -rf "$BUILD" && mkdir -p "$BUILD/classes" "$BUILD/dex"

# 1. Compile Java sources
javac --release 17 -cp "$ANDROID_JAR" -d "$BUILD/classes" \
  voice-capsule-src/com/wispr/keyboard/*.java

# 2. Convert bytecode to DEX (classes7.dex)
"$BT/d8" --lib "$ANDROID_JAR" --min-api 26 \
  --output "$BUILD/dex" $(find "$BUILD/classes" -name '*.class')
cp "$BUILD/dex/classes.dex" "$BUILD/classes7.dex"

# 3. Replace classes7.dex and strip old META-INF signatures
cp "$APK_IN" "$BUILD/repack.apk"
python3 - "$BUILD/repack.apk" "$BUILD/classes7.dex" <<'PY'
import sys, zipfile, os
apk_path, dex_path = sys.argv[1], sys.argv[2]
with open(dex_path, 'rb') as f:
    new_dex = f.read()
out_path = apk_path + '.new'
with zipfile.ZipFile(apk_path, 'r') as zin, zipfile.ZipFile(out_path, 'w') as zout:
    for item in zin.infolist():
        name = item.filename
        if name == 'classes7.dex':
            continue
        if name.startswith('META-INF/') and name.endswith(('.SF', '.RSA', '.DSA', '.EC')):
            continue
        zout.writestr(item, zin.read(name))
    zi = zipfile.ZipInfo('classes7.dex')
    zi.compress_type = zipfile.ZIP_DEFLATED
    zout.writestr(zi, new_dex)
os.replace(out_path, apk_path)
PY

# 4. Align
"$BT/zipalign" -p -f 4 "$BUILD/repack.apk" "$BUILD/aligned.apk"

# 5. Generate a local debug keystore (once) & sign (v1/v2/v3)
KS="$BUILD/debug.keystore"
keytool -genkey -v -keystore "$KS" -storepass android -alias androiddebugkey \
  -keypass android -keyalg RSA -keysize 2048 -validity 10000 \
  -dname "CN=Android Debug,O=Android,C=US"

"$BT/apksigner" sign --ks "$KS" --ks-pass pass:android --key-pass pass:android \
  --ks-key-alias androiddebugkey \
  --v1-signing-enabled true --v2-signing-enabled true --v3-signing-enabled true \
  --out "$BUILD/signed.apk" "$BUILD/aligned.apk"

# 6. Verify signature & hook signatures
"$BT/apksigner" verify --verbose "$BUILD/signed.apk"
"$BT/dexdump" -d "$BUILD/classes7.dex" | grep -E "maybePrompt:\(Landroid/content/Context;\)|commitWisprTranscript|onWisprAudioLevel"
```

---

## Testing Checklist

- Install on Android 13+ (`adb install -r -g signed.apk`)
- Enable & select `com.wispr.flowapp/com.wispr.keyboard.WisprKeyboardImeService`
- Verify Dark & Light theme switching
- Test swipe left, continuous drag left, reverse swipe right, swipe up (Send/Search), swipe down (switch back)
- Check `adb logcat -d -s AndroidRuntime:E` for zero crashes
