package com.wispr.keyboard;

import android.content.Context;
import android.os.Build;
import android.os.VibrationAttributes;
import android.os.VibrationEffect;
import android.os.Vibrator;
import android.os.VibratorManager;
import android.view.HapticFeedbackConstants;
import android.view.View;

/**
 * Real, tactile physical vibration pulses (createOneShot / createWaveform with USAGE_TOUCH)
 * so every tap, hold, undo, redo, and swipe produces a crisp, unmistakable buzz.
 */
final class PremiumHaptics {
    private PremiumHaptics() {}

    static void playStart(Context ctx, View anchor) {
        vibrateOneShot(ctx, 28L, 255, anchor, HapticFeedbackConstants.VIRTUAL_KEY);
    }

    static void playStop(Context ctx, View anchor) {
        vibrateOneShot(ctx, 20L, 220, anchor, HapticFeedbackConstants.CLOCK_TICK);
    }

    static void playAction(Context ctx, View anchor) {
        vibrateOneShot(ctx, 22L, 230, anchor, HapticFeedbackConstants.VIRTUAL_KEY);
    }

    static void playSuccess(Context ctx, View anchor) {
        try {
            Vibrator v = getVibrator(ctx);
            if (v != null && v.hasVibrator()) {
                long[] timings = {0L, 18L, 38L, 24L};
                int[] amps = {0, 210, 0, 255};
                if (Build.VERSION.SDK_INT >= Build.VERSION_CODES.O) {
                    VibrationEffect effect = VibrationEffect.createWaveform(timings, amps, -1);
                    dispatch(v, effect);
                } else {
                    v.vibrate(timings, -1);
                }
                return;
            }
        } catch (Throwable ignored) {}
        if (anchor != null) {
            anchor.performHapticFeedback(
                    HapticFeedbackConstants.VIRTUAL_KEY,
                    HapticFeedbackConstants.FLAG_IGNORE_GLOBAL_SETTING);
        }
    }

    static void playSwitch(Context ctx, View anchor) {
        vibrateOneShot(ctx, 16L, 190, anchor, HapticFeedbackConstants.CLOCK_TICK);
    }

    private static void vibrateOneShot(Context ctx, long ms, int amplitude, View anchor, int constant) {
        try {
            Vibrator v = getVibrator(ctx);
            if (v != null && v.hasVibrator()) {
                if (Build.VERSION.SDK_INT >= Build.VERSION_CODES.O) {
                    dispatch(v, VibrationEffect.createOneShot(ms, amplitude));
                } else {
                    v.vibrate(ms);
                }
                return;
            }
        } catch (Throwable ignored) {}
        if (anchor != null) {
            anchor.performHapticFeedback(constant, HapticFeedbackConstants.FLAG_IGNORE_GLOBAL_SETTING);
        }
    }

    private static void dispatch(Vibrator v, VibrationEffect effect) {
        if (Build.VERSION.SDK_INT >= 33) {
            VibrationAttributes attrs = new VibrationAttributes.Builder()
                    .setUsage(VibrationAttributes.USAGE_TOUCH)
                    .build();
            v.vibrate(effect, attrs);
        } else {
            v.vibrate(effect);
        }
    }

    private static Vibrator getVibrator(Context ctx) {
        if (ctx == null) return null;
        try {
            if (Build.VERSION.SDK_INT >= Build.VERSION_CODES.S) {
                VibratorManager vm = (VibratorManager) ctx.getSystemService(Context.VIBRATOR_MANAGER_SERVICE);
                return vm != null ? vm.getDefaultVibrator() : null;
            }
            return (Vibrator) ctx.getSystemService(Context.VIBRATOR_SERVICE);
        } catch (Throwable ignored) {
            return null;
        }
    }
}
