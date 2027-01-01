package com.wispr.keyboard;

import android.content.ComponentName;
import android.content.Context;
import android.content.Intent;
import android.os.Bundle;
import android.os.Handler;
import android.os.Looper;
import android.speech.RecognitionListener;
import android.speech.RecognizerIntent;
import android.speech.SpeechRecognizer;

import java.util.ArrayList;

public final class FlowVoiceBridge {
    private static final String VOICE_SERVICE_CLASS =
            "app.badfella.extension.wisprflow.FlowVoiceInputService";

    public interface Callback {
        void onStateChanged(int state, String label);
        void onRmsChanged(float rmsDb);
        void onPartialText(String text);
        void onFinalText(String text);
        void onError(String message);
    }

    public static final int STATE_IDLE = 0;
    public static final int STATE_LISTENING = 1;
    public static final int STATE_PROCESSING = 2;

    private final Context context;
    private final Callback callback;
    private final Handler mainHandler = new Handler(Looper.getMainLooper());
    private SpeechRecognizer recognizer;
    private int state = STATE_IDLE;
    private boolean stopRequested = false;

    public FlowVoiceBridge(Context context, Callback callback) {
        this.context = context.getApplicationContext();
        this.callback = callback;
    }

    public int getState() { return state; }

    public boolean isActive() {
        return state == STATE_LISTENING || state == STATE_PROCESSING;
    }

    public void start() {
        mainHandler.post(() -> {
            if (state == STATE_LISTENING) return;
            stopRequested = false;
            ensureRecognizer();
            Intent intent = new Intent(RecognizerIntent.ACTION_RECOGNIZE_SPEECH);
            intent.putExtra(RecognizerIntent.EXTRA_LANGUAGE_MODEL, RecognizerIntent.LANGUAGE_MODEL_FREE_FORM);
            intent.putExtra(RecognizerIntent.EXTRA_PARTIAL_RESULTS, true);
            intent.putExtra(RecognizerIntent.EXTRA_CALLING_PACKAGE, context.getPackageName());
            setState(STATE_LISTENING, "Listening…");
            try {
                recognizer.startListening(intent);
            } catch (Throwable t) {
                setState(STATE_IDLE, "");
                callback.onError("Could not start mic");
            }
        });
    }

    public void stop() {
        mainHandler.post(() -> {
            if (recognizer != null && state == STATE_LISTENING) {
                stopRequested = true;
                setState(STATE_PROCESSING, "Thinking…");
                try {
                    recognizer.stopListening();
                } catch (Throwable ignored) {}
            }
        });
    }

    public void cancel() {
        mainHandler.post(() -> {
            stopRequested = false;
            if (recognizer != null) {
                try {
                    recognizer.cancel();
                } catch (Throwable ignored) {}
            }
            setState(STATE_IDLE, "");
        });
    }

    public void destroy() {
        mainHandler.post(() -> {
            if (recognizer != null) {
                try {
                    recognizer.destroy();
                } catch (Throwable ignored) {}
                recognizer = null;
            }
            state = STATE_IDLE;
        });
    }

    public void onDirectCommitDelivered() {
        mainHandler.post(() -> {
            stopRequested = false;
            setState(STATE_IDLE, "");
        });
    }

    private void ensureRecognizer() {
        if (recognizer != null) return;
        ComponentName component = new ComponentName(context.getPackageName(), VOICE_SERVICE_CLASS);
        recognizer = SpeechRecognizer.createSpeechRecognizer(context, component);
        recognizer.setRecognitionListener(new RecognitionListener() {
            @Override public void onReadyForSpeech(Bundle params) { setState(STATE_LISTENING, "Listening…"); }
            @Override public void onBeginningOfSpeech() { setState(STATE_LISTENING, "Listening…"); }
            @Override public void onRmsChanged(float rmsdB) { callback.onRmsChanged(rmsdB); }
            @Override public void onBufferReceived(byte[] buffer) {}
            @Override public void onEndOfSpeech() {
                if (state == STATE_LISTENING) setState(STATE_PROCESSING, "Thinking…");
            }
            @Override public void onError(int error) {
                String msg;
                switch (error) {
                    case SpeechRecognizer.ERROR_AUDIO: msg = "Audio error"; break;
                    case SpeechRecognizer.ERROR_CLIENT: msg = stopRequested ? "" : "Sign in first"; break;
                    case SpeechRecognizer.ERROR_INSUFFICIENT_PERMISSIONS: msg = "Allow mic"; break;
                    case SpeechRecognizer.ERROR_NETWORK:
                    case SpeechRecognizer.ERROR_NETWORK_TIMEOUT: msg = "No network"; break;
                    case SpeechRecognizer.ERROR_NO_MATCH:
                    case SpeechRecognizer.ERROR_SPEECH_TIMEOUT: msg = ""; break;
                    case SpeechRecognizer.ERROR_RECOGNIZER_BUSY: msg = "Busy"; break;
                    default: msg = ""; break;
                }
                boolean benign = stopRequested || msg.isEmpty();
                stopRequested = false;
                setState(STATE_IDLE, benign ? "" : msg);
                if (!benign) callback.onError(msg);
            }
            @Override public void onResults(Bundle results) {
                stopRequested = false;
                ArrayList<String> matches = results != null
                        ? results.getStringArrayList(SpeechRecognizer.RESULTS_RECOGNITION) : null;
                if (matches != null && !matches.isEmpty() && matches.get(0) != null && !matches.get(0).isEmpty()) {
                    callback.onFinalText(matches.get(0));
                }
                setState(STATE_IDLE, "");
            }
            @Override public void onPartialResults(Bundle partialResults) {
                ArrayList<String> matches = partialResults != null
                        ? partialResults.getStringArrayList(SpeechRecognizer.RESULTS_RECOGNITION) : null;
                if (matches != null && !matches.isEmpty() && matches.get(0) != null) {
                    callback.onPartialText(matches.get(0));
                }
            }
            @Override public void onEvent(int eventType, Bundle params) {}
        });
    }

    private void setState(int newState, String label) {
        this.state = newState;
        callback.onStateChanged(newState, label);
    }
}
