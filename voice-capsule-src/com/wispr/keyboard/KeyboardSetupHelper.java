package com.wispr.keyboard;

import android.app.Activity;
import android.app.AlertDialog;
import android.content.Context;
import android.content.Intent;
import android.content.SharedPreferences;
import android.os.Handler;
import android.os.Looper;
import android.provider.Settings;
import android.view.inputmethod.InputMethodInfo;
import android.view.inputmethod.InputMethodManager;

import java.util.List;

public final class KeyboardSetupHelper {
    private static final String PREFS = "wispr_keyboard_prefs";
    private static final String KEY_PROMPTED = "keyboard_setup_prompted";
    private static final String IME_CLASS = "com.wispr.keyboard.WisprKeyboardImeService";
    private static final Handler MAIN = new Handler(Looper.getMainLooper());

    private KeyboardSetupHelper() {}

    public static void maybePrompt(final Context context) {
        if (context == null) return;
        try {
            if (isImeEnabled(context)) return;
            SharedPreferences prefs = context.getSharedPreferences(PREFS, Context.MODE_PRIVATE);
            if (prefs.getBoolean(KEY_PROMPTED, false)) return;
            prefs.edit().putBoolean(KEY_PROMPTED, true).apply();
        } catch (Throwable ignored) {
            return;
        }

        MAIN.post(() -> {
            try {
                if (context instanceof Activity) {
                    final Activity activity = (Activity) context;
                    if (activity.isFinishing() || activity.isDestroyed()) return;
                    final boolean enabled = isImeEnabled(activity);
                    String msg = enabled
                            ? "Select Wispr Voice Capsule to switch to it whenever you want Rambler voice dictation."
                            : "Enable Wispr Voice Capsule in Keyboard Settings, then switch to it when you want voice typing.";

                    new AlertDialog.Builder(activity)
                            .setTitle("Set up Wispr Voice Capsule")
                            .setMessage(msg)
                            .setPositiveButton(enabled ? "Choose Keyboard" : "Open Settings", (d, w) -> {
                                try {
                                    if (isImeEnabled(activity)) {
                                        showPicker(activity);
                                    } else {
                                        Intent intent = new Intent(Settings.ACTION_INPUT_METHOD_SETTINGS);
                                        intent.addFlags(Intent.FLAG_ACTIVITY_NEW_TASK);
                                        activity.startActivity(intent);
                                    }
                                } catch (Throwable ignored) {}
                            })
                            .setNegativeButton("Later", null)
                            .show();
                }
            } catch (Throwable ignored) {}
        });
    }

    public static boolean isImeEnabled(Context ctx) {
        try {
            InputMethodManager imm = (InputMethodManager) ctx.getSystemService(Context.INPUT_METHOD_SERVICE);
            if (imm == null) return false;
            List<InputMethodInfo> list = imm.getEnabledInputMethodList();
            String pkg = ctx.getPackageName();
            for (InputMethodInfo info : list) {
                if (pkg.equals(info.getPackageName()) && IME_CLASS.equals(info.getServiceName())) {
                    return true;
                }
            }
        } catch (Throwable ignored) {}
        return false;
    }

    public static void showPicker(Context ctx) {
        try {
            InputMethodManager imm = (InputMethodManager) ctx.getSystemService(Context.INPUT_METHOD_SERVICE);
            if (imm != null) imm.showInputMethodPicker();
        } catch (Throwable ignored) {}
    }
}
