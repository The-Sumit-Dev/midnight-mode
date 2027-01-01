package com.wispr.keyboard;

import android.Manifest;
import android.animation.ValueAnimator;
import android.app.Dialog;
import android.content.Context;
import android.content.Intent;
import android.content.pm.PackageManager;
import android.content.res.Configuration;
import android.graphics.Canvas;
import android.graphics.Color;
import android.graphics.Outline;
import android.graphics.Paint;
import android.graphics.Path;
import android.graphics.RadialGradient;
import android.graphics.RectF;
import android.graphics.RuntimeShader;
import android.graphics.Shader;
import android.graphics.Typeface;
import android.graphics.drawable.ColorDrawable;
import android.graphics.drawable.GradientDrawable;
import android.inputmethodservice.InputMethodService;
import android.os.Build;
import android.os.Handler;
import android.os.Looper;
import android.text.TextUtils;
import android.util.TypedValue;
import android.view.Gravity;
import android.view.KeyEvent;
import android.view.MotionEvent;
import android.view.View;
import android.view.ViewOutlineProvider;
import android.view.Window;
import android.view.WindowInsetsController;
import android.view.animation.DecelerateInterpolator;
import android.view.animation.OvershootInterpolator;
import android.view.inputmethod.EditorInfo;
import android.view.inputmethod.InputConnection;
import android.view.inputmethod.InputMethodManager;
import android.widget.FrameLayout;
import android.widget.LinearLayout;
import android.widget.TextView;

import java.util.ArrayDeque;

/**
 * Full-width voice capsule IME inside a rounded-top-corner tray:
 * - Outer tray: 24dp rounded top-left & top-right corners (transparent window cutout!),
 *   flush bottom matching the phone's nav bar.
 * - Capsule: full width (MATCH_PARENT) with clean 8dp left & right margins, same 58dp height.
 * - Real physical vibration via PremiumHaptics (createOneShot/createWaveform + USAGE_TOUCH).
 * - Gestures (when idle):
 *     * Short tap (<280ms)        -> toggle hands-free dictation
 *     * Hold (>=280ms) + release  -> hold-to-talk
 *     * Swipe/drag RIGHT -> LEFT  -> delete 1 word immediately, keep dragging word-by-word
 *     * Drag/swipe LEFT  -> RIGHT -> restore deleted words one-by-one (even in same drag)
 *     * Swipe UP                  -> smart editor action (Search / Send / Go / Done / Enter)
 *     * Swipe DOWN                -> switch back to PixelBoard / previous keyboard
 * - Right button cycle: Mic -> Stop -> Spinner -> Undo -> Redo -> Mic
 * - Fixes: deletedWordStack cleared on new dictation/transcript/Undo/Redo/Send/field switch;
 *   Undo/Redo resets to Mic on swipe-up Send OR when the app's own Send empties the field.
 */
public class WisprKeyboardImeService extends InputMethodService {
    private static volatile WisprKeyboardImeService activeInstance;
    private static volatile long lastAudioLevelNs = 0L;
    private static final Handler MAIN = new Handler(Looper.getMainLooper());

    private static final int DARK_BACKDROP  = 0xFF000000;
    private static final int DARK_CAPSULE   = 0xFF1E2026;
    private static final int DARK_BORDER    = 0x38FFFFFF;

    private static final int LIGHT_BACKDROP = 0xFFFFFFFF;
    private static final int LIGHT_CAPSULE  = 0xFF000000;
    private static final int LIGHT_BORDER   = 0x22000000;

    private static final int RIGHT_MIC        = 0;
    private static final int RIGHT_STOP       = 1;
    private static final int RIGHT_PROCESSING = 2;
    private static final int RIGHT_UNDO       = 3;
    private static final int RIGHT_REDO       = 4;

    private static final int MAX_DELETED_WORDS = 40;
    private static final long HOLD_THRESHOLD_MS = 280L;

    private FlowVoiceBridge voiceBridge;
    private FrameLayout outerRoot;
    private GradientDrawable outerTrayBg;
    private FrameLayout capsuleCard;
    private GradientDrawable capsuleBorderBg;
    private RamblerWaveView waveView;
    private VoiceBarsView barsView;
    private TextView hintText;
    private KeyboardIconView keyboardBtn;
    private RightActionButton rightButton;

    private boolean isDarkMode = true;
    private int currentState = FlowVoiceBridge.STATE_IDLE;
    private int rightMode = RIGHT_MIC;

    private String lastTranscript = null;
    private String activeFieldKey = "";
    private final ArrayDeque<String> deletedWordStack = new ArrayDeque<>();
    private boolean selfEditing = false;

    private float touchDownX = 0f;
    private float touchDownY = 0f;
    private float dragAnchorX = 0f;
    private boolean swipeActive = false;
    private boolean verticalFired = false;
    private boolean holdingToTalk = false;
    private int dragDeletedCount = 0;
    private int dragRestoredCount = 0;

    private final Runnable badgeHideRunnable = this::hideBadge;
    private final Runnable holdToTalkRunnable = () -> {
        if (!swipeActive && !verticalFired && currentState == FlowVoiceBridge.STATE_IDLE) {
            if (hasMicPermission() && voiceBridge != null) {
                holdingToTalk = true;
                deletedWordStack.clear();
                PremiumHaptics.playStart(this, capsuleCard);
                bounceView(capsuleCard, 0.97f);
                voiceBridge.start();
            }
        }
    };

    public static boolean commitWisprTranscript(final String text) {
        final WisprKeyboardImeService svc = activeInstance;
        if (svc == null || text == null || text.isEmpty()) return false;
        MAIN.post(() -> svc.deliverTranscript(text));
        return true;
    }

    public static void onWisprAudioLevel(final float rawLevel) {
        final WisprKeyboardImeService svc = activeInstance;
        if (svc == null) return;
        lastAudioLevelNs = System.nanoTime();
        float clamped = rawLevel;
        if (Float.isNaN(clamped) || clamped < 0f) clamped = 0f;
        if (clamped > 1f) clamped = 1f;
        final float level;
        if (clamped < 0.04f) {
            level = 0f;
        } else {
            float g = (clamped - 0.04f) / 0.96f;
            level = Math.min(1f, (float) Math.pow(g, 0.58));
        }
        MAIN.post(() -> svc.pushLiveAudioLevel(level));
    }

    private void pushLiveAudioLevel(float level) {
        if (barsView != null) barsView.pushSample(level);
        if (waveView != null) waveView.setVoiceLevel(level);
    }

    private void resetTransientState(boolean resetRightToMic) {
        lastTranscript = null;
        deletedWordStack.clear();
        if (resetRightToMic && currentState == FlowVoiceBridge.STATE_IDLE) {
            rightMode = RIGHT_MIC;
            if (rightButton != null) rightButton.setRightMode(RIGHT_MIC);
        }
    }

    private boolean isInputFieldEmpty() {
        InputConnection ic = getCurrentInputConnection();
        if (ic == null) return false;
        CharSequence before = ic.getTextBeforeCursor(1, 0);
        CharSequence after = ic.getTextAfterCursor(1, 0);
        boolean bEmpty = (before == null || before.length() == 0);
        boolean aEmpty = (after == null || after.length() == 0);
        return bEmpty && aEmpty;
    }

    private void deliverTranscript(String text) {
        selfEditing = true;
        try {
            InputConnection ic = getCurrentInputConnection();
            if (ic != null) ic.commitText(text, 1);
        } finally {
            MAIN.postDelayed(() -> selfEditing = false, 120L);
        }
        PremiumHaptics.playSuccess(this, capsuleCard);
        deletedWordStack.clear();
        lastTranscript = text;
        rightMode = RIGHT_UNDO;
        if (voiceBridge != null) voiceBridge.onDirectCommitDelivered();
        applyState(FlowVoiceBridge.STATE_IDLE, "");
        if (rightButton != null) rightButton.setRightMode(RIGHT_UNDO);
    }

    private boolean readIsDarkMode(Configuration cfg) {
        if (cfg == null) cfg = getResources().getConfiguration();
        int uiMode = cfg.uiMode & Configuration.UI_MODE_NIGHT_MASK;
        return uiMode == Configuration.UI_MODE_NIGHT_YES;
    }

    @Override
    public void onCreate() {
        super.onCreate();
        activeInstance = this;
        isDarkMode = readIsDarkMode(getResources().getConfiguration());
        voiceBridge = new FlowVoiceBridge(this, new FlowVoiceBridge.Callback() {
            @Override
            public void onStateChanged(int state, String label) {
                MAIN.post(() -> applyState(state, label));
            }

            @Override
            public void onRmsChanged(float rmsDb) {
                if (System.nanoTime() - lastAudioLevelNs < 250_000_000L) return;
                float norm = (rmsDb + 2f) / 10f;
                if (norm < 0f) norm = 0f;
                if (norm > 1f) norm = 1f;
                float level = (norm < 0.05f) ? 0f : (float) Math.pow(norm, 0.65);
                MAIN.post(() -> pushLiveAudioLevel(level));
            }

            @Override public void onPartialText(String text) {}

            @Override
            public void onFinalText(String text) {
                if (!TextUtils.isEmpty(text)) MAIN.post(() -> deliverTranscript(text));
            }

            @Override
            public void onError(String message) {
                MAIN.post(() -> {
                    pushLiveAudioLevel(0f);
                    applyState(FlowVoiceBridge.STATE_IDLE, message);
                });
            }
        });
    }

    @Override
    public void onStartInput(EditorInfo attribute, boolean restarting) {
        super.onStartInput(attribute, restarting);
        String newKey = (attribute == null) ? "" :
                (attribute.packageName + ":" + attribute.fieldId + ":" + attribute.inputType);
        if (!restarting && !newKey.equals(activeFieldKey)) {
            activeFieldKey = newKey;
            resetTransientState(true);
        } else if (!selfEditing && isInputFieldEmpty()) {
            if (rightMode == RIGHT_UNDO || !deletedWordStack.isEmpty()) {
                resetTransientState(true);
            }
        }
    }

    @Override
    public void onUpdateSelection(int oldSelStart, int oldSelEnd,
                                  int newSelStart, int newSelEnd,
                                  int candidatesStart, int candidatesEnd) {
        super.onUpdateSelection(oldSelStart, oldSelEnd, newSelStart, newSelEnd, candidatesStart, candidatesEnd);
        if (selfEditing || swipeActive) return;
        if (newSelStart == 0 && newSelEnd == 0 && currentState == FlowVoiceBridge.STATE_IDLE) {
            if (rightMode == RIGHT_UNDO && isInputFieldEmpty()) {
                resetTransientState(true);
            }
        }
    }

    @Override
    public void onConfigurationChanged(Configuration newConfig) {
        super.onConfigurationChanged(newConfig);
        boolean dark = readIsDarkMode(newConfig);
        if (dark != isDarkMode) {
            isDarkMode = dark;
            applyTheme();
        }
    }

    @Override
    public void onDestroy() {
        MAIN.removeCallbacks(holdToTalkRunnable);
        MAIN.removeCallbacks(badgeHideRunnable);
        if (activeInstance == this) activeInstance = null;
        if (waveView != null) waveView.stopLoop();
        if (barsView != null) barsView.stopLoop();
        if (rightButton != null) rightButton.stopLoop();
        if (voiceBridge != null) {
            voiceBridge.destroy();
            voiceBridge = null;
        }
        super.onDestroy();
    }

    private void applyTheme() {
        float density = getResources().getDisplayMetrics().density;
        int backdrop = isDarkMode ? DARK_BACKDROP : LIGHT_BACKDROP;
        int capsuleBg = isDarkMode ? DARK_CAPSULE : LIGHT_CAPSULE;
        int border = isDarkMode ? DARK_BORDER : LIGHT_BORDER;

        // Keep window & decor TRANSPARENT so the 24dp rounded top corners cut cleanly over the app!
        try {
            Dialog d = getWindow();
            if (d != null && d.getWindow() != null) {
                Window w = d.getWindow();
                w.setBackgroundDrawable(new ColorDrawable(Color.TRANSPARENT));
                w.setNavigationBarColor(backdrop);
                View decor = w.getDecorView();
                if (decor != null) {
                    decor.setBackgroundColor(Color.TRANSPARENT);
                    if (Build.VERSION.SDK_INT >= Build.VERSION_CODES.R) {
                        WindowInsetsController ic = w.getInsetsController();
                        if (ic != null) {
                            int mask = WindowInsetsController.APPEARANCE_LIGHT_NAVIGATION_BARS;
                            ic.setSystemBarsAppearance(isDarkMode ? 0 : mask, mask);
                        }
                    }
                }
            }
        } catch (Throwable ignored) {}

        if (outerTrayBg != null) {
            outerTrayBg.setColor(backdrop);
        }
        if (capsuleBorderBg != null) {
            capsuleBorderBg.setColor(capsuleBg);
            capsuleBorderBg.setStroke(Math.max(1, dp(1, density)), border);
        }
        if (waveView != null) waveView.setCapsuleSurface(capsuleBg);
        if (hintText != null) {
            hintText.setTextColor(0xFFF3F4FF);
            hintText.setShadowLayer(dp(3, density), 0, dp(1, density), 0xAA000000);
        }
    }

    @Override
    public View onCreateInputView() {
        final float density = getResources().getDisplayMetrics().density;
        final float swipeStartPx = dp(28, density);
        final float dragStepPx = dp(26, density);
        final float verticalSwipePx = dp(26, density);
        final float trayTopRadius = dp(24, density);
        isDarkMode = readIsDarkMode(getResources().getConfiguration());

        // Outer tray with 24dp rounded top-left & top-right corners (flush bottom)
        outerRoot = new FrameLayout(this);
        outerTrayBg = new GradientDrawable();
        outerTrayBg.setShape(GradientDrawable.RECTANGLE);
        outerTrayBg.setCornerRadii(new float[]{
                trayTopRadius, trayTopRadius,   // top-left
                trayTopRadius, trayTopRadius,   // top-right
                0f, 0f,                         // bottom-right
                0f, 0f                          // bottom-left
        });
        outerRoot.setBackground(outerTrayBg);
        // Clean 24dp left/right margins so horizontal swipe/drag avoids system edge back-gesture
        outerRoot.setPadding(dp(24, density), dp(12, density), dp(24, density), dp(12, density));

        int capsuleH = dp(58, density);
        float radiusPx = capsuleH / 2f;
        capsuleCard = new FrameLayout(this);
        capsuleCard.setElevation(0f);
        capsuleCard.setClickable(true);
        capsuleCard.setFocusable(true);

        capsuleBorderBg = new GradientDrawable();
        capsuleBorderBg.setShape(GradientDrawable.RECTANGLE);
        capsuleBorderBg.setCornerRadius(radiusPx);
        capsuleCard.setBackground(capsuleBorderBg);

        capsuleCard.setOutlineProvider(new ViewOutlineProvider() {
            @Override
            public void getOutline(View view, Outline outline) {
                outline.setRoundRect(0, 0, view.getWidth(), view.getHeight(), radiusPx);
            }
        });
        capsuleCard.setClipToOutline(true);

        waveView = new RamblerWaveView(this, radiusPx);
        capsuleCard.addView(waveView, new FrameLayout.LayoutParams(
                FrameLayout.LayoutParams.MATCH_PARENT,
                FrameLayout.LayoutParams.MATCH_PARENT));

        capsuleCard.setOnTouchListener((v, event) -> {
            switch (event.getActionMasked()) {
                case MotionEvent.ACTION_DOWN:
                    touchDownX = event.getX();
                    touchDownY = event.getY();
                    dragAnchorX = touchDownX;
                    swipeActive = false;
                    verticalFired = false;
                    holdingToTalk = false;
                    dragDeletedCount = 0;
                    dragRestoredCount = 0;
                    MAIN.removeCallbacks(holdToTalkRunnable);
                    if (currentState == FlowVoiceBridge.STATE_IDLE) {
                        MAIN.postDelayed(holdToTalkRunnable, HOLD_THRESHOLD_MS);
                    }
                    return true;

                case MotionEvent.ACTION_MOVE: {
                    float totalDx = event.getX() - touchDownX;
                    float totalDy = event.getY() - touchDownY;
                    if (holdingToTalk) return true;

                    if (Math.abs(totalDx) > dp(12, density) || Math.abs(totalDy) > dp(12, density)) {
                        MAIN.removeCallbacks(holdToTalkRunnable);
                    }
                    if (currentState != FlowVoiceBridge.STATE_IDLE) return true;

                    // Vertical swipe UP (smart Search/Send/Enter) or DOWN (switch to keyboard)
                    if (!swipeActive && !verticalFired && Math.abs(totalDy) >= verticalSwipePx
                            && Math.abs(totalDy) > Math.abs(totalDx) * 1.25f) {
                        verticalFired = true;
                        if (totalDy < 0) {
                            performSmartEditorAction();
                        } else {
                            PremiumHaptics.playSwitch(this, capsuleCard);
                            nudgeVertical(1);
                            MAIN.postDelayed(this::switchBackToPreviousKeyboard, 90L);
                        }
                        return true;
                    }
                    if (verticalFired) return true;

                    // Horizontal swipe/continuous drag (LEFT = delete words, RIGHT = restore words)
                    if (!swipeActive && Math.abs(totalDx) >= swipeStartPx
                            && Math.abs(totalDx) > Math.abs(totalDy) * 1.2f) {
                        swipeActive = true;
                        if (totalDx < 0) {
                            if (deleteOneWord()) {
                                dragDeletedCount++;
                                showBadge(dragDeletedCount == 1 ? "-1 word" : ("-" + dragDeletedCount + " words"));
                                nudgeCapsule(-1);
                            }
                        } else {
                            if (restoreOneWord()) {
                                dragRestoredCount++;
                                showBadge(dragRestoredCount == 1 ? "+1 word" : ("+" + dragRestoredCount + " words"));
                                nudgeCapsule(1);
                            }
                        }
                        dragAnchorX = event.getX();
                        return true;
                    }

                    if (swipeActive) {
                        float stepDx = event.getX() - dragAnchorX;
                        if (stepDx <= -dragStepPx) {
                            int steps = (int) ((-stepDx) / dragStepPx);
                            for (int s = 0; s < steps; s++) {
                                if (deleteOneWord()) {
                                    dragDeletedCount++;
                                    dragRestoredCount = 0;
                                    showBadge("-" + dragDeletedCount + (dragDeletedCount == 1 ? " word" : " words"));
                                }
                            }
                            if (steps > 0) {
                                dragAnchorX = event.getX();
                                nudgeCapsule(-1);
                            }
                        } else if (stepDx >= dragStepPx) {
                            int steps = (int) (stepDx / dragStepPx);
                            for (int s = 0; s < steps; s++) {
                                if (restoreOneWord()) {
                                    dragRestoredCount++;
                                    dragDeletedCount = 0;
                                    showBadge("+" + dragRestoredCount + (dragRestoredCount == 1 ? " word" : " words"));
                                }
                            }
                            if (steps > 0) {
                                dragAnchorX = event.getX();
                                nudgeCapsule(1);
                            }
                        }
                    }
                    return true;
                }

                case MotionEvent.ACTION_UP:
                    MAIN.removeCallbacks(holdToTalkRunnable);
                    if (holdingToTalk) {
                        holdingToTalk = false;
                        if (currentState == FlowVoiceBridge.STATE_LISTENING && voiceBridge != null) {
                            PremiumHaptics.playStop(this, capsuleCard);
                            voiceBridge.stop();
                        }
                    } else if (!swipeActive && !verticalFired) {
                        float dx = event.getX() - touchDownX;
                        float dy = event.getY() - touchDownY;
                        if (Math.abs(dx) < swipeStartPx && Math.abs(dy) < verticalSwipePx) {
                            toggleMic(capsuleCard);
                        }
                    }
                    swipeActive = false;
                    verticalFired = false;
                    return true;

                case MotionEvent.ACTION_CANCEL:
                    MAIN.removeCallbacks(holdToTalkRunnable);
                    holdingToTalk = false;
                    swipeActive = false;
                    verticalFired = false;
                    return true;
            }
            return false;
        });

        LinearLayout row = new LinearLayout(this);
        row.setOrientation(LinearLayout.HORIZONTAL);
        row.setGravity(Gravity.CENTER_VERTICAL);
        row.setPadding(dp(12, density), 0, dp(12, density), 0);

        keyboardBtn = new KeyboardIconView(this);
        keyboardBtn.setLayoutParams(new LinearLayout.LayoutParams(dp(40, density), dp(40, density)));
        keyboardBtn.setContentDescription("Switch to keyboard");
        keyboardBtn.setClickable(true);
        keyboardBtn.setOnClickListener(v -> {
            PremiumHaptics.playSwitch(this, v);
            bounceView(capsuleCard, 0.985f);
            switchBackToPreviousKeyboard();
        });
        row.addView(keyboardBtn);

        FrameLayout centerBox = new FrameLayout(this);
        LinearLayout.LayoutParams centerLp = new LinearLayout.LayoutParams(0, FrameLayout.LayoutParams.MATCH_PARENT, 1f);
        centerLp.setMargins(dp(10, density), 0, dp(10, density), 0);
        centerBox.setLayoutParams(centerLp);

        barsView = new VoiceBarsView(this);
        barsView.setVisibility(View.GONE);
        centerBox.addView(barsView, new FrameLayout.LayoutParams(
                dp(168, density), dp(38, density), Gravity.CENTER));

        hintText = new TextView(this);
        hintText.setText("Tap to speak!");
        hintText.setTextSize(TypedValue.COMPLEX_UNIT_SP, 13.5f);
        hintText.setTypeface(Typeface.create("sans-serif-medium", Typeface.NORMAL));
        hintText.setSingleLine(true);
        hintText.setGravity(Gravity.CENTER);
        hintText.setVisibility(View.VISIBLE);
        centerBox.addView(hintText, new FrameLayout.LayoutParams(
                FrameLayout.LayoutParams.MATCH_PARENT,
                FrameLayout.LayoutParams.WRAP_CONTENT,
                Gravity.CENTER));

        row.addView(centerBox);

        rightButton = new RightActionButton(this);
        rightButton.setLayoutParams(new LinearLayout.LayoutParams(dp(40, density), dp(40, density)));
        rightButton.setContentDescription("Voice, undo, or redo");
        rightButton.setClickable(true);
        rightButton.setOnClickListener(this::onRightButtonClick);
        row.addView(rightButton);

        capsuleCard.addView(row, new FrameLayout.LayoutParams(
                FrameLayout.LayoutParams.MATCH_PARENT,
                FrameLayout.LayoutParams.MATCH_PARENT));

        // Full width of the screen minus the 8dp left & right padding on outerRoot, same 58dp height
        FrameLayout.LayoutParams cardLp = new FrameLayout.LayoutParams(
                FrameLayout.LayoutParams.MATCH_PARENT, capsuleH);
        cardLp.gravity = Gravity.CENTER_HORIZONTAL | Gravity.BOTTOM;
        outerRoot.addView(capsuleCard, cardLp);

        applyTheme();
        return outerRoot;
    }

    @Override
    public void onStartInputView(EditorInfo info, boolean restarting) {
        super.onStartInputView(info, restarting);
        isDarkMode = readIsDarkMode(getResources().getConfiguration());
        applyTheme();
        if (capsuleCard != null) {
            capsuleCard.setAlpha(0f);
            capsuleCard.setTranslationY(dp(10, getResources().getDisplayMetrics().density));
            capsuleCard.setScaleX(0.98f);
            capsuleCard.setScaleY(0.98f);
            capsuleCard.animate()
                    .alpha(1f)
                    .translationY(0f)
                    .scaleX(1f)
                    .scaleY(1f)
                    .setDuration(200)
                    .setInterpolator(new DecelerateInterpolator(2.2f))
                    .start();
        }
        if (waveView != null) waveView.startLoop();
        if (barsView != null) barsView.startLoop();
        if (rightButton != null) {
            rightButton.setRightMode(rightMode);
            rightButton.startLoop();
        }
    }

    @Override
    public void onFinishInputView(boolean finishingInput) {
        MAIN.removeCallbacks(holdToTalkRunnable);
        MAIN.removeCallbacks(badgeHideRunnable);
        holdingToTalk = false;
        if (waveView != null) waveView.stopLoop();
        if (barsView != null) barsView.stopLoop();
        if (rightButton != null) rightButton.stopLoop();
        if (voiceBridge != null && voiceBridge.isActive()) {
            voiceBridge.cancel();
        }
        super.onFinishInputView(finishingInput);
    }

    private void showBadge(String text) {
        if (hintText == null || barsView == null || TextUtils.isEmpty(text)) return;
        MAIN.removeCallbacks(badgeHideRunnable);
        hintText.animate().cancel();
        hintText.setText(text);
        hintText.setAlpha(1f);
        hintText.setVisibility(View.VISIBLE);
        barsView.setVisibility(View.GONE);
        MAIN.postDelayed(badgeHideRunnable, 720L);
    }

    private void hideBadge() {
        if (hintText == null || barsView == null) return;
        if (currentState != FlowVoiceBridge.STATE_IDLE) return;
        hintText.animate()
                .alpha(0f)
                .setDuration(140)
                .withEndAction(() -> {
                    if (currentState == FlowVoiceBridge.STATE_IDLE) {
                        hintText.setText("Tap to speak!");
                        hintText.setVisibility(View.VISIBLE);
                        hintText.animate().alpha(1f).setDuration(160).start();
                        if (barsView != null) barsView.setVisibility(View.GONE);
                    } else {
                        hintText.setVisibility(View.GONE);
                        hintText.setAlpha(1f);
                        if (barsView != null) barsView.setVisibility(View.VISIBLE);
                    }
                })
                .start();
    }

    private void performSmartEditorAction() {
        InputConnection ic = getCurrentInputConnection();
        if (ic == null) return;
        EditorInfo info = getCurrentInputEditorInfo();
        int action = (info != null) ? (info.imeOptions & EditorInfo.IME_MASK_ACTION) : EditorInfo.IME_ACTION_UNSPECIFIED;
        boolean handled = false;
        String label = "Enter";

        switch (action) {
            case EditorInfo.IME_ACTION_SEARCH:
                handled = ic.performEditorAction(EditorInfo.IME_ACTION_SEARCH);
                label = "Search";
                break;
            case EditorInfo.IME_ACTION_SEND:
                handled = ic.performEditorAction(EditorInfo.IME_ACTION_SEND);
                label = "Sent";
                break;
            case EditorInfo.IME_ACTION_GO:
                handled = ic.performEditorAction(EditorInfo.IME_ACTION_GO);
                label = "Go";
                break;
            case EditorInfo.IME_ACTION_DONE:
                handled = ic.performEditorAction(EditorInfo.IME_ACTION_DONE);
                label = "Done";
                break;
            case EditorInfo.IME_ACTION_NEXT:
                handled = ic.performEditorAction(EditorInfo.IME_ACTION_NEXT);
                label = "Next";
                break;
            case EditorInfo.IME_ACTION_PREVIOUS:
                handled = ic.performEditorAction(EditorInfo.IME_ACTION_PREVIOUS);
                label = "Back";
                break;
            default:
                break;
        }
        if (!handled) {
            ic.sendKeyEvent(new KeyEvent(KeyEvent.ACTION_DOWN, KeyEvent.KEYCODE_ENTER));
            ic.sendKeyEvent(new KeyEvent(KeyEvent.ACTION_UP, KeyEvent.KEYCODE_ENTER));
        }
        resetTransientState(true);
        PremiumHaptics.playAction(this, capsuleCard);
        showBadge(label);
        nudgeVertical(-1);
    }

    private void onRightButtonClick(View v) {
        if (rightMode == RIGHT_UNDO) {
            performUndoTranscript(v);
        } else if (rightMode == RIGHT_REDO) {
            performRedoTranscript(v);
        } else {
            toggleMic(v);
        }
    }

    private void performUndoTranscript(View v) {
        bounceView(capsuleCard, 0.98f);
        deletedWordStack.clear();
        if (TextUtils.isEmpty(lastTranscript)) {
            rightMode = RIGHT_MIC;
            if (rightButton != null) rightButton.setRightMode(RIGHT_MIC);
            return;
        }
        InputConnection ic = getCurrentInputConnection();
        if (ic == null) return;

        int len = lastTranscript.length();
        CharSequence before = ic.getTextBeforeCursor(len, 0);
        if (before != null && before.toString().equals(lastTranscript)) {
            selfEditing = true;
            try {
                ic.deleteSurroundingText(len, 0);
            } finally {
                MAIN.postDelayed(() -> selfEditing = false, 150L);
            }
            PremiumHaptics.playStop(this, v);
            showBadge("Undone");
            rightMode = RIGHT_REDO;
            if (rightButton != null) rightButton.setRightMode(RIGHT_REDO);
        } else {
            lastTranscript = null;
            rightMode = RIGHT_MIC;
            if (rightButton != null) rightButton.setRightMode(RIGHT_MIC);
        }
    }

    private void performRedoTranscript(View v) {
        bounceView(capsuleCard, 0.98f);
        deletedWordStack.clear();
        if (!TextUtils.isEmpty(lastTranscript)) {
            selfEditing = true;
            try {
                InputConnection ic = getCurrentInputConnection();
                if (ic != null) ic.commitText(lastTranscript, 1);
            } finally {
                MAIN.postDelayed(() -> selfEditing = false, 150L);
            }
            PremiumHaptics.playAction(this, v);
            showBadge("Restored");
        }
        lastTranscript = null;
        rightMode = RIGHT_MIC;
        if (rightButton != null) rightButton.setRightMode(RIGHT_MIC);
    }

    private boolean deleteOneWord() {
        InputConnection ic = getCurrentInputConnection();
        if (ic == null) return false;
        CharSequence before = ic.getTextBeforeCursor(80, 0);
        if (before == null || before.length() == 0) return false;

        String s = before.toString();
        int end = s.length();
        int i = end;
        while (i > 0 && Character.isWhitespace(s.charAt(i - 1))) i--;
        while (i > 0 && !Character.isWhitespace(s.charAt(i - 1))) i--;
        int deleteLen = end - i;
        if (deleteLen <= 0) return false;

        String deleted = s.substring(i, end);
        selfEditing = true;
        try {
            ic.deleteSurroundingText(deleteLen, 0);
        } finally {
            MAIN.postDelayed(() -> selfEditing = false, 100L);
        }
        if (deletedWordStack.size() >= MAX_DELETED_WORDS) {
            deletedWordStack.removeFirst();
        }
        deletedWordStack.addLast(deleted);
        PremiumHaptics.playStop(this, capsuleCard);
        return true;
    }

    private boolean restoreOneWord() {
        if (deletedWordStack.isEmpty()) return false;
        InputConnection ic = getCurrentInputConnection();
        if (ic == null) return false;

        String word = deletedWordStack.removeLast();
        selfEditing = true;
        try {
            ic.commitText(word, 1);
        } finally {
            MAIN.postDelayed(() -> selfEditing = false, 100L);
        }
        PremiumHaptics.playAction(this, capsuleCard);
        return true;
    }

    private void nudgeCapsule(int direction) {
        if (capsuleCard == null) return;
        float dx = direction * dp(7, getResources().getDisplayMetrics().density);
        capsuleCard.animate().cancel();
        capsuleCard.animate()
                .translationX(dx)
                .setDuration(60)
                .withEndAction(() -> capsuleCard.animate()
                        .translationX(0f)
                        .setDuration(140)
                        .setInterpolator(new OvershootInterpolator(2.0f))
                        .start())
                .start();
    }

    private void nudgeVertical(int direction) {
        if (capsuleCard == null) return;
        float dy = direction * dp(8, getResources().getDisplayMetrics().density);
        capsuleCard.animate().cancel();
        capsuleCard.animate()
                .translationY(dy)
                .setDuration(75)
                .withEndAction(() -> capsuleCard.animate()
                        .translationY(0f)
                        .setDuration(150)
                        .setInterpolator(new OvershootInterpolator(2.0f))
                        .start())
                .start();
    }

    private void toggleMic(View v) {
        bounceView(capsuleCard, 0.98f);
        if (!hasMicPermission()) {
            PremiumHaptics.playSwitch(this, v);
            showBadge("Allow mic in app");
            Intent launch = getPackageManager().getLaunchIntentForPackage(getPackageName());
            if (launch != null) {
                launch.addFlags(Intent.FLAG_ACTIVITY_NEW_TASK);
                startActivity(launch);
            }
            return;
        }
        if (voiceBridge == null) return;
        if (currentState == FlowVoiceBridge.STATE_LISTENING) {
            PremiumHaptics.playStop(this, v);
            voiceBridge.stop();
        } else if (currentState == FlowVoiceBridge.STATE_IDLE) {
            deletedWordStack.clear();
            PremiumHaptics.playStart(this, v);
            voiceBridge.start();
        }
    }

    private void bounceView(View target, float downScale) {
        if (target == null) return;
        target.animate().cancel();
        target.animate()
                .scaleX(downScale)
                .scaleY(downScale)
                .setDuration(65)
                .withEndAction(() -> target.animate()
                        .scaleX(1f)
                        .scaleY(1f)
                        .setDuration(150)
                        .setInterpolator(new OvershootInterpolator(1.8f))
                        .start())
                .start();
    }

    private void applyState(int state, String label) {
        currentState = state;
        boolean showErrorHint = (state == FlowVoiceBridge.STATE_IDLE && !TextUtils.isEmpty(label));
        if (hintText != null && barsView != null) {
            if (showErrorHint) {
                MAIN.removeCallbacks(badgeHideRunnable);
                hintText.setText(label);
                hintText.setAlpha(1f);
                hintText.setVisibility(View.VISIBLE);
                barsView.setVisibility(View.GONE);
            } else if (state == FlowVoiceBridge.STATE_IDLE) {
                MAIN.removeCallbacks(badgeHideRunnable);
                hintText.animate().cancel();
                hintText.setText("Tap to speak!");
                hintText.setAlpha(1f);
                hintText.setVisibility(View.VISIBLE);
                barsView.setVisibility(View.GONE);
            } else {
                MAIN.removeCallbacks(badgeHideRunnable);
                hintText.animate().cancel();
                hintText.setVisibility(View.GONE);
                barsView.setVisibility(View.VISIBLE);
            }
        }
        if (waveView != null) waveView.setMode(state);
        if (barsView != null) barsView.setMode(state);

        if (state == FlowVoiceBridge.STATE_LISTENING) {
            rightMode = RIGHT_STOP;
        } else if (state == FlowVoiceBridge.STATE_PROCESSING) {
            rightMode = RIGHT_PROCESSING;
        } else if (rightMode != RIGHT_UNDO && rightMode != RIGHT_REDO) {
            rightMode = RIGHT_MIC;
        }
        if (rightButton != null) rightButton.setRightMode(rightMode);
    }

    private void switchBackToPreviousKeyboard() {
        if (voiceBridge != null) voiceBridge.cancel();
        InputMethodManager imm = (InputMethodManager) getSystemService(Context.INPUT_METHOD_SERVICE);
        if (imm != null) {
            try {
                if (Build.VERSION.SDK_INT >= Build.VERSION_CODES.P && switchToPreviousInputMethod()) {
                    return;
                }
            } catch (Throwable ignored) {}
            imm.showInputMethodPicker();
        }
    }

    private boolean hasMicPermission() {
        return checkSelfPermission(Manifest.permission.RECORD_AUDIO) == PackageManager.PERMISSION_GRANTED;
    }

    private static int dp(float v, float density) {
        return Math.round(v * density);
    }

    private static final class VoiceBarsView extends View {
        private static final int BAR_COUNT = 13;
        private static final float[] PROFILE = {
                0.38f, 0.56f, 0.74f, 0.88f, 0.96f, 1.00f, 1.00f, 1.00f, 0.96f, 0.88f, 0.74f, 0.56f, 0.38f
        };

        private final Paint paint = new Paint(Paint.ANTI_ALIAS_FLAG);
        private final float density;
        private final float[] barHeights = new float[BAR_COUNT];
        private final float[] history = new float[BAR_COUNT];
        private ValueAnimator loop;
        private long lastNs = 0L;
        private long lastSampleNs = 0L;
        private float shiftAccum = 0f;
        private float t = 0f;
        private float latestLevel = 0f;
        private float peakHold = 0f;
        private int mode = FlowVoiceBridge.STATE_IDLE;

        VoiceBarsView(Context ctx) {
            super(ctx);
            this.density = ctx.getResources().getDisplayMetrics().density;
            paint.setStyle(Paint.Style.FILL);
        }

        void pushSample(float level) {
            this.latestLevel = Math.max(0f, Math.min(1f, level));
            if (this.latestLevel > this.peakHold) this.peakHold = this.latestLevel;
            this.lastSampleNs = System.nanoTime();
        }

        void setMode(int mode) {
            this.mode = mode;
            if (mode == FlowVoiceBridge.STATE_IDLE) {
                this.latestLevel = 0f;
                this.peakHold = 0f;
            }
        }

        void startLoop() {
            if (loop != null) return;
            lastNs = System.nanoTime();
            loop = ValueAnimator.ofFloat(0f, 1f);
            loop.setRepeatCount(ValueAnimator.INFINITE);
            loop.setDuration(1000L);
            loop.addUpdateListener(a -> {
                long now = System.nanoTime();
                float dt = Math.min(0.05f, Math.max(0.001f, (now - lastNs) / 1e9f));
                lastNs = now;
                t += dt;

                float currentIn = (now - lastSampleNs < 220_000_000L) ? latestLevel : 0f;
                peakHold = Math.max(currentIn, peakHold - dt * 4.5f);

                shiftAccum += dt;
                if (shiftAccum >= 0.055f) {
                    shiftAccum = 0f;
                    int mid = BAR_COUNT / 2;
                    for (int i = 0; i < mid; i++) {
                        history[i] = history[i + 1];
                        history[BAR_COUNT - 1 - i] = history[BAR_COUNT - 2 - i];
                    }
                    history[mid] = (mode == FlowVoiceBridge.STATE_LISTENING) ? peakHold : 0f;
                    peakHold = currentIn;
                }

                for (int i = 0; i < BAR_COUNT; i++) {
                    float target;
                    if (mode == FlowVoiceBridge.STATE_LISTENING) {
                        float raw = history[i];
                        if (raw < 0.02f) {
                            target = 0f;
                        } else {
                            float flutter = 0.86f + 0.14f * (float) Math.sin(t * 16f + i * 1.9f);
                            target = Math.min(1f, raw * flutter * PROFILE[i] * 1.15f);
                        }
                    } else if (mode == FlowVoiceBridge.STATE_PROCESSING) {
                        float wave = 0.5f + 0.5f * (float) Math.sin(t * 6.5f - i * 0.62f);
                        target = 0.08f + 0.58f * wave * wave * (0.65f + 0.35f * PROFILE[i]);
                    } else {
                        float breathe = 0.5f + 0.5f * (float) Math.sin(t * 1.8f + i * 0.5f);
                        target = 0.02f + 0.04f * breathe;
                    }
                    float speed = (target > barHeights[i]) ? 24f : 10.5f;
                    barHeights[i] += (target - barHeights[i]) * Math.min(1f, dt * speed);
                }
                invalidate();
            });
            loop.start();
        }

        void stopLoop() {
            if (loop != null) {
                loop.cancel();
                loop = null;
            }
        }

        @Override
        protected void onDraw(Canvas canvas) {
            float w = getWidth();
            float h = getHeight();
            if (w <= 0 || h <= 0) return;

            float barW = 3.2f * density;
            float gap = (w - BAR_COUNT * barW) / (BAR_COUNT - 1);
            float cy = h * 0.5f;
            float maxBarH = h - 4f * density;
            float minBarH = 3.8f * density;

            for (int i = 0; i < BAR_COUNT; i++) {
                float frac = Math.max(0f, Math.min(1f, barHeights[i]));
                float bh = minBarH + frac * (maxBarH - minBarH);
                float left = i * (barW + gap);
                float top = cy - bh * 0.5f;
                float right = left + barW;
                float bottom = cy + bh * 0.5f;

                int alpha;
                int rgb;
                if (mode == FlowVoiceBridge.STATE_LISTENING) {
                    alpha = Math.round(130 + 125 * Math.min(1f, frac * 1.4f));
                    rgb = (frac > 0.35f) ? 0xFFFFFF : 0xD8DFFF;
                } else if (mode == FlowVoiceBridge.STATE_PROCESSING) {
                    alpha = Math.round(115 + 140 * frac);
                    rgb = 0xC8D2FF;
                } else {
                    alpha = Math.round(105 + 45 * frac);
                    rgb = 0xD8DDF7;
                }
                paint.setColor((alpha << 24) | rgb);
                canvas.drawRoundRect(left, top, right, bottom, barW * 0.5f, barW * 0.5f, paint);
            }
        }
    }

    private static final class RamblerWaveView extends View {
        private static final String RAMBLER_AGSL =
                "uniform float2 size;\n" +
                "uniform float dp;\n" +
                "uniform float glowLvl;\n" +
                "uniform float bandsLvl;\n" +
                "uniform float dotsAlpha;\n" +
                "uniform float drift;\n" +
                "uniform float morph;\n" +
                "uniform float time;\n" +
                "uniform float opened;\n" +
                "uniform float cover;\n" +
                "uniform float blend;\n" +
                "uniform float lift;\n" +
                "uniform float edgeRest;\n" +
                "uniform float edgeGain;\n" +
                "layout(color) uniform half4 glowColor;\n" +
                "layout(color) uniform half4 dotColor;\n" +
                "layout(color) uniform half4 surface;\n" +
                "\n" +
                "const float PI = 3.14159265;\n" +
                "const float BAR = 51.0;\n" +
                "const float CELL = 3.75;\n" +
                "const float DOT_MAX = 0.37;\n" +
                "const float DOT_MIN = -0.07;\n" +
                "const float CORE = 0.22;\n" +
                "const float SILENT_SOFT = 0.28;\n" +
                "const float REF_R = 48.0;\n" +
                "\n" +
                "float2 turn(float2 v, float a) {\n" +
                "    float c = cos(a);\n" +
                "    float s = sin(a);\n" +
                "    return float2(c * v.x + s * v.y, -s * v.x + c * v.y);\n" +
                "}\n" +
                "float vhash(float2 c) { return fract(sin(dot(c, float2(12.9898, 78.233))) * 43758.5453); }\n" +
                "float3 vnoise(float2 p) {\n" +
                "    float2 i = floor(p);\n" +
                "    float2 f = fract(p);\n" +
                "    float2 u = f * f * (3.0 - 2.0 * f);\n" +
                "    float2 du = 6.0 * f * (1.0 - f);\n" +
                "    float a = vhash(i);\n" +
                "    float k1 = vhash(i + float2(1.0, 0.0)) - a;\n" +
                "    float k2 = vhash(i + float2(0.0, 1.0)) - a;\n" +
                "    float k3 = vhash(i + float2(1.0, 1.0)) - a - k1 - k2;\n" +
                "    return float3(a + k1 * u.x + k2 * u.y + k3 * u.x * u.y, du * float2(k1 + k3 * u.y, k2 + k3 * u.x));\n" +
                "}\n" +
                "float3 ghash(float3 c) {\n" +
                "    return fract(sin(float3(dot(c, float3(127.1, 311.7, 74.7)), dot(c, float3(269.5, 183.3, 246.1)),\n" +
                "        dot(c, float3(113.5, 271.9, 124.6)))) * 43758.5453) * 2.0 - 1.0;\n" +
                "}\n" +
                "float corner(float3 i, float3 f, float3 o) { return dot(ghash(i + o), f - o); }\n" +
                "float gnoise(float3 p) {\n" +
                "    float3 i = floor(p);\n" +
                "    float3 f = fract(p);\n" +
                "    float3 u = f * f * f * (f * (f * 6.0 - 15.0) + 10.0);\n" +
                "    float x00 = mix(corner(i, f, float3(0.0, 0.0, 0.0)), corner(i, f, float3(1.0, 0.0, 0.0)), u.x);\n" +
                "    float x10 = mix(corner(i, f, float3(0.0, 1.0, 0.0)), corner(i, f, float3(1.0, 1.0, 0.0)), u.x);\n" +
                "    float x01 = mix(corner(i, f, float3(0.0, 0.0, 1.0)), corner(i, f, float3(1.0, 0.0, 1.0)), u.x);\n" +
                "    float x11 = mix(corner(i, f, float3(0.0, 1.0, 1.0)), corner(i, f, float3(1.0, 1.0, 1.0)), u.x);\n" +
                "    return 1.6 * mix(mix(x00, x10, u.y), mix(x01, x11, u.y), u.z);\n" +
                "}\n" +
                "float glowNoise(float2 q) {\n" +
                "    return clamp(0.5 + 0.5 * gnoise(float3(q / BAR, morph) * 0.27), 0.0, 1.0);\n" +
                "}\n" +
                "float glowAlpha(float u, float2 q, float2 hq) {\n" +
                "    float e = edgeRest + edgeGain * glowLvl + (glowNoise(hq) - 0.5) * (13.0 + 25.0 * glowLvl);\n" +
                "    float x = (e - u) / (6.0 * mix(SILENT_SOFT, 1.0, glowLvl));\n" +
                "    return 1.0 / (1.0 + exp(-x / (0.5 * (1.0 + 2.0 * glowNoise(q)))));\n" +
                "}\n" +
                "half4 band(float u, float f, half3 inner, half3 outer) {\n" +
                "    float t = clamp((f + 1.0 - u) / (f + 1.0), 0.0, 1.0);\n" +
                "    float m = t * t * (3.0 - 2.0 * t);\n" +
                "    float b = 0.5 * f * clamp(1.0 - u / f, 0.0, 1.0);\n" +
                "    float sdf = -min(u, f - u);\n" +
                "    float k = m * (1.0 - smoothstep(-1.0 - b, 1.0 + b, sdf)) * (1.0 - smoothstep(-1.0, 1.0, sdf));\n" +
                "    return half4(mix(outer, inner, half(m)) * half(k), half(k));\n" +
                "}\n" +
                "half3 lighten(half3 d, half4 s) { return s.rgb + d - min(s.rgb, d * s.a); }\n" +
                "float3 field(float2 c) {\n" +
                "    float2 b = c / 35.0;\n" +
                "    return vnoise(turn(b, PI * sin(time * 0.1)) + time * float2(0.6, 0.9) + float2(37.2, 11.7));\n" +
                "}\n" +
                "float2 neighbour(int k) {\n" +
                "    if (k == 1) return float2(1.0, 0.0);\n" +
                "    if (k == 2) return float2(-1.0, 0.0);\n" +
                "    if (k == 3) return float2(0.0, 1.0);\n" +
                "    if (k == 4) return float2(0.0, -1.0);\n" +
                "    return float2(0.0);\n" +
                "}\n" +
                "float diamonds(float2 p, float2 c) {\n" +
                "    float2 d = p - c;\n" +
                "    float2 g = 0.70710678 * float2(d.x - d.y, d.x + d.y) / (CELL * dp);\n" +
                "    float2 i = floor(g);\n" +
                "    float2 f = fract(g);\n" +
                "    float coverVal = 0.0;\n" +
                "    for (int k = 0; k < 5; k++) {\n" +
                "        float2 o = neighbour(k);\n" +
                "        float3 n = field((i + o + 0.5) * CELL);\n" +
                "        float2 push = turn(2.0 * n.yz, 2.0 * PI * (n.x + 0.2 * time) * -1.79);\n" +
                "        push /= 1.0 + (abs(push.x) + abs(push.y)) / 0.35;\n" +
                "        float2 rel = f - (0.5 + o + push * 2.0);\n" +
                "        coverVal = max(coverVal, step(max(abs(rel.x), abs(rel.y)), mix(DOT_MIN, DOT_MAX, n.x)));\n" +
                "    }\n" +
                "    return coverVal;\n" +
                "}\n" +
                "half4 main(float2 p) {\n" +
                "    float2 c = size * 0.5;\n" +
                "    float R = max(1.0, min(size.x, size.y) * 0.5 / dp);\n" +
                "    float2 q = (p - c) / dp * (REF_R / R);\n" +
                "    float2 qs = float2(q.x * (1.0 - min(blend, 0.95)), q.y - lift * REF_R);\n" +
                "    float u = length(qs) / cover;\n" +
                "    float rw = 25.0;\n" +
                "    float tw = atan(qs.y, qs.x) + drift * BAR / rw;\n" +
                "    float2 hq = rw * float2(cos(tw), sin(tw));\n" +
                "    float reveal = 1.0 / (1.0 + exp(6.0 * (u - 2.0 * BAR / 3.0) / BAR));\n" +
                "    float open = 1.0 / (1.0 + exp(6.0 * (u - 2.0 * REF_R * opened - BAR / 3.0) / BAR));\n" +
                "    float shown = min(reveal, open);\n" +
                "    float a = glowAlpha(u, q + float2(-drift * BAR, 0.0), hq) * shown;\n" +
                "    float e0 = edgeRest + edgeGain * glowLvl;\n" +
                "    float pale = 0.6 * smoothstep(0.35 * e0, e0, u) * (1.0 - glowLvl);\n" +
                "    half3 tone = mix(glowColor.rgb, mix(glowColor.rgb, half3(1.0), 0.35), half(pale));\n" +
                "    half3 col = mix(surface.rgb, tone, half(a));\n" +
                "    float f = min(BAR / 3.0 * (1.0 + bandsLvl), 0.9 * e0) * dp;\n" +
                "    col = lighten(col, band(u * dp, f, glowColor.rgb, glowColor.rgb) * half(0.9 * shown));\n" +
                "    col = lighten(col, band(u * dp, 0.5 * f, half3(1.0), glowColor.rgb) * half(CORE * shown));\n" +
                "    float area = max(0.0, 1.0 - u / BAR) * smoothstep(-1.32 * BAR, 0.0, -min(u, BAR - u));\n" +
                "    float dots = clamp(dotsAlpha * area * diamonds(p, c) * a, 0.0, 1.0);\n" +
                "    return half4(mix(col, dotColor.rgb, half(dots)), 1.0);\n" +
                "}\n";

        private final float cornerRadiusPx;
        private final float density;
        private final Paint paint = new Paint(Paint.ANTI_ALIAS_FLAG);
        private final Path clipPath = new Path();
        private final RectF clipRect = new RectF();
        private Object shaderObj;
        private boolean useShader = false;
        private int surfaceColor = DARK_CAPSULE;

        private ValueAnimator loop;
        private long lastFrameNs = 0L;
        private float drift = 0f;
        private float morph = 0f;
        private float time = 1.2f;
        private float smoothGlow = 0.28f;
        private float smoothBands = 0.18f;
        private float smoothDots = 0.78f;
        private float voiceLevel = 0f;
        private int mode = FlowVoiceBridge.STATE_IDLE;

        RamblerWaveView(Context context, float cornerRadiusPx) {
            super(context);
            this.cornerRadiusPx = cornerRadiusPx;
            this.density = context.getResources().getDisplayMetrics().density;
            if (Build.VERSION.SDK_INT >= 33) {
                try {
                    RuntimeShader rs = new RuntimeShader(RAMBLER_AGSL);
                    rs.setColorUniform("glowColor", 0xFF8896E6);
                    rs.setColorUniform("dotColor", 0xFFE2E6FF);
                    rs.setColorUniform("surface", surfaceColor);
                    shaderObj = rs;
                    useShader = true;
                } catch (Throwable ignored) {
                    useShader = false;
                }
            }
        }

        void setCapsuleSurface(int color) {
            this.surfaceColor = color;
            if (useShader && Build.VERSION.SDK_INT >= 33 && shaderObj instanceof RuntimeShader) {
                ((RuntimeShader) shaderObj).setColorUniform("surface", color);
            }
            invalidate();
        }

        void setVoiceLevel(float level) {
            this.voiceLevel = Math.max(0f, Math.min(1f, level));
        }

        void setMode(int mode) {
            this.mode = mode;
            if (mode == FlowVoiceBridge.STATE_IDLE) this.voiceLevel = 0f;
        }

        void startLoop() {
            if (loop != null) return;
            lastFrameNs = System.nanoTime();
            loop = ValueAnimator.ofFloat(0f, 1f);
            loop.setRepeatCount(ValueAnimator.INFINITE);
            loop.setDuration(1000L);
            loop.addUpdateListener(anim -> {
                long now = System.nanoTime();
                float dt = Math.min(0.05f, Math.max(0.001f, (now - lastFrameNs) / 1e9f));
                lastFrameNs = now;

                float live = (now - lastAudioLevelNs < 220_000_000L) ? voiceLevel : 0f;
                float targetGlow, targetBands, targetDots, driftSpeed, morphSpeed;

                if (mode == FlowVoiceBridge.STATE_LISTENING) {
                    targetGlow = 0.22f + live * 0.78f;
                    targetBands = 0.14f + live * 0.86f;
                    targetDots = 0.55f + live * 0.95f;
                    driftSpeed = 0.18f + live * 0.55f;
                    morphSpeed = 0.85f * (1.0f + 7.5f * live);
                } else if (mode == FlowVoiceBridge.STATE_PROCESSING) {
                    float pulse = 0.5f + 0.5f * (float) Math.sin(time * 4.2f);
                    targetGlow = 0.45f + 0.42f * pulse;
                    targetBands = 0.35f + 0.48f * pulse;
                    targetDots = 1.05f + 0.35f * pulse;
                    driftSpeed = 0.65f;
                    morphSpeed = 2.6f;
                } else {
                    float breathe = 0.5f + 0.5f * (float) Math.sin(time * 1.3f);
                    targetGlow = 0.22f + 0.10f * breathe;
                    targetBands = 0.12f + 0.08f * breathe;
                    targetDots = 0.62f + 0.20f * breathe;
                    driftSpeed = 0.12f;
                    morphSpeed = 0.65f;
                }

                float k = Math.min(1f, dt * 10.5f);
                smoothGlow += (targetGlow - smoothGlow) * k;
                smoothBands += (targetBands - smoothBands) * k;
                smoothDots += (targetDots - smoothDots) * k;
                drift -= driftSpeed * dt;
                morph += morphSpeed * dt;
                time += dt;
                invalidate();
            });
            loop.start();
        }

        void stopLoop() {
            if (loop != null) {
                loop.cancel();
                loop = null;
            }
        }

        @Override
        protected void onDraw(Canvas canvas) {
            int w = getWidth();
            int h = getHeight();
            if (w <= 0 || h <= 0) return;
            clipRect.set(0f, 0f, w, h);
            clipPath.reset();
            clipPath.addRoundRect(clipRect, cornerRadiusPx, cornerRadiusPx, Path.Direction.CW);
            int save = canvas.save();
            canvas.clipPath(clipPath);

            if (useShader && Build.VERSION.SDK_INT >= 33 && shaderObj instanceof RuntimeShader) {
                RuntimeShader rs = (RuntimeShader) shaderObj;
                rs.setFloatUniform("size", w, h);
                rs.setFloatUniform("dp", density);
                rs.setFloatUniform("glowLvl", smoothGlow);
                rs.setFloatUniform("bandsLvl", smoothBands);
                rs.setFloatUniform("dotsAlpha", smoothDots);
                rs.setFloatUniform("drift", drift);
                rs.setFloatUniform("morph", morph);
                rs.setFloatUniform("time", time);
                rs.setFloatUniform("opened", 1.0f);
                rs.setFloatUniform("cover", 2.5f);
                rs.setFloatUniform("blend", 0.78f);
                rs.setFloatUniform("lift", 0.45f);
                rs.setFloatUniform("edgeRest", 14.0f);
                rs.setFloatUniform("edgeGain", 22.0f);
                paint.setShader(rs);
                canvas.drawRect(0f, 0f, w, h, paint);
            } else {
                canvas.drawColor(surfaceColor);
                float r = w * (0.36f + 0.30f * smoothGlow);
                Shader grad = new RadialGradient(
                        w * 0.5f, h * 0.95f, r,
                        new int[]{0xCC9AA6F2, 0x667E8CE0, surfaceColor & 0x00FFFFFF},
                        new float[]{0f, 0.5f, 1f},
                        Shader.TileMode.CLAMP);
                paint.setShader(grad);
                canvas.drawRect(0f, 0f, w, h, paint);
                paint.setShader(null);
            }
            canvas.restoreToCount(save);
        }
    }

    private static final class KeyboardIconView extends View {
        private final Paint stroke = new Paint(Paint.ANTI_ALIAS_FLAG);
        private final Paint dot = new Paint(Paint.ANTI_ALIAS_FLAG);
        private final float d;

        KeyboardIconView(Context ctx) {
            super(ctx);
            this.d = ctx.getResources().getDisplayMetrics().density;
            stroke.setStyle(Paint.Style.STROKE);
            stroke.setColor(0xE0FFFFFF);
            stroke.setStrokeWidth(1.55f * d);
            dot.setStyle(Paint.Style.FILL);
            dot.setColor(0xE0FFFFFF);
        }

        @Override
        protected void onDraw(Canvas c) {
            float cx = getWidth() * 0.5f;
            float cy = getHeight() * 0.5f;
            float hw = 10.5f * d;
            float hh = 7.2f * d;
            c.drawRoundRect(cx - hw, cy - hh, cx + hw, cy + hh, 2.2f * d, 2.2f * d, stroke);
            float r = 1.05f * d;
            for (int colIdx = -2; colIdx <= 2; colIdx++) {
                c.drawCircle(cx + colIdx * 3.2f * d, cy - 2.6f * d, r, dot);
                if (colIdx >= -1 && colIdx <= 1) {
                    c.drawCircle(cx + colIdx * 3.2f * d, cy + 0.6f * d, r, dot);
                }
            }
            c.drawRoundRect(cx - 4.6f * d, cy + 3.0f * d, cx + 4.6f * d, cy + 4.7f * d,
                    0.8f * d, 0.8f * d, dot);
        }
    }

    private static final class RightActionButton extends View {
        private final Paint fill = new Paint(Paint.ANTI_ALIAS_FLAG);
        private final Paint fg = new Paint(Paint.ANTI_ALIAS_FLAG);
        private final Path arrowPath = new Path();
        private final float d;
        private int rightMode = RIGHT_MIC;
        private float angle = 0f;
        private ValueAnimator spin;

        RightActionButton(Context ctx) {
            super(ctx);
            this.d = ctx.getResources().getDisplayMetrics().density;
            fill.setStyle(Paint.Style.FILL);
            fg.setColor(Color.WHITE);
            fg.setStrokeCap(Paint.Cap.ROUND);
            fg.setStrokeJoin(Paint.Join.ROUND);
        }

        void setRightMode(int mode) {
            this.rightMode = mode;
            invalidate();
        }

        void startLoop() {
            if (spin != null) return;
            spin = ValueAnimator.ofFloat(0f, 360f);
            spin.setDuration(1100L);
            spin.setRepeatCount(ValueAnimator.INFINITE);
            spin.addUpdateListener(a -> {
                if (rightMode == RIGHT_PROCESSING) {
                    angle = (float) a.getAnimatedValue();
                    invalidate();
                }
            });
            spin.start();
        }

        void stopLoop() {
            if (spin != null) {
                spin.cancel();
                spin = null;
            }
        }

        @Override
        protected void onDraw(Canvas c) {
            float cx = getWidth() * 0.5f;
            float cy = getHeight() * 0.5f;
            float r = Math.min(cx, cy) - 2f * d;

            if (rightMode == RIGHT_STOP) {
                fill.setColor(0xFF5666E0);
                c.drawCircle(cx, cy, r, fill);
                fg.setStyle(Paint.Style.FILL);
                float hs = 5.8f * d;
                c.drawRoundRect(cx - hs, cy - hs, cx + hs, cy + hs, 2.4f * d, 2.4f * d, fg);
            } else if (rightMode == RIGHT_PROCESSING) {
                fill.setColor(0x408896E6);
                c.drawCircle(cx, cy, r, fill);
                fg.setStyle(Paint.Style.STROKE);
                fg.setStrokeWidth(2.1f * d);
                float sr = 7.5f * d;
                RectF oval = new RectF(cx - sr, cy - sr, cx + sr, cy + sr);
                c.drawArc(oval, angle, 245f, false, fg);
            } else if (rightMode == RIGHT_UNDO) {
                fill.setColor(0x36FFFFFF);
                c.drawCircle(cx, cy, r, fill);
                drawCurvedArrow(c, cx, cy, true);
            } else if (rightMode == RIGHT_REDO) {
                fill.setColor(0xFF5666E0);
                c.drawCircle(cx, cy, r, fill);
                drawCurvedArrow(c, cx, cy, false);
            } else {
                fill.setColor(0x2EFFFFFF);
                c.drawCircle(cx, cy, r, fill);
                fg.setStyle(Paint.Style.FILL);
                float mw = 3.0f * d;
                float mh = 5.1f * d;
                c.drawRoundRect(cx - mw, cy - mh - 1.4f * d, cx + mw, cy + mh - 2.3f * d, mw, mw, fg);
                fg.setStyle(Paint.Style.STROKE);
                fg.setStrokeWidth(1.7f * d);
                RectF arc = new RectF(cx - 5.3f * d, cy - 3.3f * d, cx + 5.3f * d, cy + 4.5f * d);
                c.drawArc(arc, 0f, 180f, false, fg);
                c.drawLine(cx, cy + 4.5f * d, cx, cy + 7.6f * d, fg);
                c.drawLine(cx - 3.2f * d, cy + 7.6f * d, cx + 3.2f * d, cy + 7.6f * d, fg);
            }
        }

        private void drawCurvedArrow(Canvas c, float cx, float cy, boolean isUndo) {
            fg.setStyle(Paint.Style.STROKE);
            fg.setStrokeWidth(1.9f * d);
            float dir = isUndo ? -1f : 1f;
            arrowPath.reset();
            arrowPath.moveTo(cx + dir * 6.0f * d, cy + 4.2f * d);
            arrowPath.cubicTo(
                    cx + dir * 5.6f * d, cy - 3.4f * d,
                    cx - dir * 1.6f * d, cy - 4.4f * d,
                    cx - dir * 6.2f * d, cy - 0.6f * d);
            c.drawPath(arrowPath, fg);

            float tipX = cx - dir * 6.4f * d;
            float tipY = cy - 0.4f * d;
            arrowPath.reset();
            arrowPath.moveTo(tipX + dir * 1.0f * d, tipY - 4.2f * d);
            arrowPath.lineTo(tipX, tipY);
            arrowPath.lineTo(tipX + dir * 4.3f * d, tipY + 0.5f * d);
            c.drawPath(arrowPath, fg);
        }
    }
}
