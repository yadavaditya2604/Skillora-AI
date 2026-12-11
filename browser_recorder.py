import streamlit as st


_BROWSER_RECORDER = st.components.v2.component(
    "skillora_browser_recorder",
    html="""
    <button id="skillora-rec-button" type="button" aria-pressed="false">
      <svg viewBox="0 0 24 24" aria-hidden="true" focusable="false">
        <path d="M12 3a3 3 0 0 0-3 3v5a3 3 0 0 0 6 0V6a3 3 0 0 0-3-3Z" />
        <path d="M19 10v1a7 7 0 0 1-14 0v-1M12 18v3m-4 0h8" />
      </svg>
      <span>Start recording</span>
    </button>
    """,
    css="""
    :host {
      display: block;
      width: 100%;
      font-family: "Inter", -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, sans-serif;
    }
    button {
      align-items: center;
      background: rgba(15, 23, 42, 0.82);
      border: 1px solid rgba(148, 163, 184, 0.42);
      border-radius: 12px;
      box-sizing: border-box;
      color: #f8fafc;
      cursor: pointer;
      display: flex;
      font-family: "Inter", -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, sans-serif;
      font-size: 14px;
      font-weight: 600;
      line-height: 1.2;
      gap: 9px;
      justify-content: center;
      height: 48px;
      min-height: 48px;
      padding: 10px 14px;
      user-select: none;
      width: 100%;
      transition: background 160ms ease, border-color 160ms ease, box-shadow 160ms ease, transform 160ms ease;
    }
    button:hover:not(:disabled) {
      background: rgba(30, 41, 59, 0.95);
      border-color: #60a5fa;
      box-shadow: 0 6px 18px rgba(37, 99, 235, 0.22);
      transform: translateY(-1px);
    }
    button:focus-visible {
      outline: 3px solid rgba(96, 165, 250, 0.62);
      outline-offset: 2px;
    }
    button.is-recording {
      background: linear-gradient(135deg, #991b1b, #dc2626);
      border-color: #fca5a5;
      box-shadow: 0 0 0 3px rgba(239, 68, 68, 0.25);
    }
    button:disabled {
      cursor: not-allowed;
      filter: saturate(0.45);
      opacity: 0.55;
    }
    svg {
      height: 19px;
      width: 19px;
      fill: none;
      stroke: currentColor;
      stroke-linecap: round;
      stroke-linejoin: round;
      stroke-width: 1.8;
    }
    """,
    js="""
    export default function (component) {
      const { parentElement, setStateValue, data } = component;
      const button = parentElement.querySelector("#skillora-rec-button");
      if (!button) return;

      const initialCapture = data?.capture ?? {
        recording: false,
        finished: true,
        audioBase64: "",
        error: "",
        captureId: "",
      };

      const controller = parentElement.__skilloraRecController ?? {
        capture: initialCapture,
        mediaRecorder: null,
        stream: null,
        chunks: [],
        startedAt: 0,
        tickTimer: null,
        cleanupListeners: null,
        captureId: initialCapture.captureId ?? "",
      };
      parentElement.__skilloraRecController = controller;

      const isActiveInBrowser = Boolean(
        controller.mediaRecorder
        || controller.capture?.recording
        || controller.capture?.finished === false
      );
      const isResetFromPython = (
        !initialCapture.recording
        && initialCapture.finished !== false
        && !initialCapture.captureId
        && !initialCapture.audioBase64
        && !initialCapture.error
      );
      const isNewServerCapture = (
        Boolean(initialCapture.captureId)
        && initialCapture.captureId !== controller.captureId
        && (Boolean(initialCapture.audioBase64) || Boolean(initialCapture.error))
      );

      if (!isActiveInBrowser && (isResetFromPython || isNewServerCapture)) {
        controller.capture = initialCapture;
        controller.captureId = initialCapture.captureId ?? "";
      }

      const formatElapsed = (ms) => {
        const secs = Math.max(0, Math.floor(ms / 1000));
        const mm = String(Math.floor(secs / 60)).padStart(2, "0");
        const ss = String(secs % 60).padStart(2, "0");
        return `${mm}:${ss}`;
      };

      const syncButton = () => {
        const rec = Boolean(controller.capture.recording);
        const processing = !rec && controller.capture.finished === false;
        button.disabled = Boolean(data?.disabled || processing);
        button.classList.toggle("is-recording", rec);
        button.setAttribute("aria-pressed", String(rec));
        const label = button.querySelector("span");
        if (rec) {
          const elapsed = controller.startedAt ? formatElapsed(Date.now() - controller.startedAt) : "00:00";
          label.textContent = `Stop recording · ${elapsed}`;
        } else if (processing) {
          label.textContent = "Processing audio…";
        } else {
          label.textContent = "Start recording";
        }
      };

      const emit = (capture) => {
        controller.capture = capture;
        setStateValue("capture", capture);
        syncButton();
      };

      const stopStreamTracks = () => {
        if (controller.tickTimer) {
          clearInterval(controller.tickTimer);
          controller.tickTimer = null;
        }
        if (controller.stream) {
          try {
            controller.stream.getTracks().forEach((t) => {
              try { t.stop(); } catch (_) {}
            });
          } catch (_) {}
          controller.stream = null;
        }
      };

      const encodeMonoWav16k = async (blob) => {
        const arrayBuf = await blob.arrayBuffer();
        const AudioCtx = window.AudioContext || window.webkitAudioContext;
        if (!AudioCtx) {
          throw new Error("Web Audio API is unavailable in this browser.");
        }
        const ctx = new AudioCtx();
        try {
          const decoded = await ctx.decodeAudioData(arrayBuf.slice(0));
          const targetRate = 16000;
          const length = Math.max(1, Math.round(decoded.duration * targetRate));
          const offline = new OfflineAudioContext(1, length, targetRate);
          const src = offline.createBufferSource();
          src.buffer = decoded;
          src.connect(offline.destination);
          src.start(0);
          const rendered = await offline.startRendering();
          const samples = rendered.getChannelData(0);

          const wavBuffer = new ArrayBuffer(44 + samples.length * 2);
          const view = new DataView(wavBuffer);
          const writeStr = (offset, s) => {
            for (let i = 0; i < s.length; i += 1) view.setUint8(offset + i, s.charCodeAt(i));
          };
          writeStr(0, "RIFF");
          view.setUint32(4, 36 + samples.length * 2, true);
          writeStr(8, "WAVE");
          writeStr(12, "fmt ");
          view.setUint32(16, 16, true);
          view.setUint16(20, 1, true);
          view.setUint16(22, 1, true);
          view.setUint32(24, targetRate, true);
          view.setUint32(28, targetRate * 2, true);
          view.setUint16(32, 2, true);
          view.setUint16(34, 16, true);
          writeStr(36, "data");
          view.setUint32(40, samples.length * 2, true);

          let offset = 44;
          for (let i = 0; i < samples.length; i += 1) {
            const clamped = Math.max(-1, Math.min(1, samples[i]));
            view.setInt16(offset, clamped < 0 ? clamped * 0x8000 : clamped * 0x7fff, true);
            offset += 2;
          }

          const bytes = new Uint8Array(wavBuffer);
          let binary = "";
          const chunkSize = 0x8000;
          for (let i = 0; i < bytes.length; i += chunkSize) {
            binary += String.fromCharCode(...bytes.subarray(i, i + chunkSize));
          }
          return btoa(binary);
        } finally {
          try { await ctx.close(); } catch (_) {}
        }
      };

      const friendlyMicError = (err) => {
        const name = String(err?.name || "");
        if (name === "NotAllowedError" || name === "PermissionDeniedError") {
          return "Microphone permission was denied. Allow microphone access in your browser site settings and try again.";
        }
        if (name === "NotFoundError" || name === "DevicesNotFoundError") {
          return "No microphone was found on this device. Connect a microphone and try again.";
        }
        if (name === "NotReadableError" || name === "TrackStartError") {
          return "Your microphone is busy in another app. Close the other app and try again.";
        }
        return `Could not access microphone: ${err?.message || name || "unknown error"}`;
      };

      const startRecording = async () => {
        if (button.disabled || controller.capture.recording || controller.capture.finished === false) return;
        if (!navigator.mediaDevices?.getUserMedia || typeof window.MediaRecorder === "undefined") {
          emit({
            recording: false,
            finished: true,
            audioBase64: "",
            error: "Browser audio recording is not supported here. Try Chrome, Edge, or Hold to speak.",
            captureId: `${Date.now()}`,
          });
          return;
        }

        const captureId = `${Date.now()}-${Math.random().toString(36).slice(2)}`;
        controller.captureId = captureId;
        controller.chunks = [];

        try {
          const stream = await navigator.mediaDevices.getUserMedia({ audio: true });
          controller.stream = stream;
          const preferredTypes = ["audio/webm;codecs=opus", "audio/webm", "audio/mp4", "audio/ogg"];
          const supportedType = preferredTypes.find((t) => window.MediaRecorder.isTypeSupported?.(t));
          const recorder = supportedType
            ? new window.MediaRecorder(stream, { mimeType: supportedType })
            : new window.MediaRecorder(stream);

          controller.mediaRecorder = recorder;
          controller.startedAt = Date.now();

          recorder.ondataavailable = (evt) => {
            if (evt.data && evt.data.size > 0) {
              controller.chunks.push(evt.data);
            }
          };

          recorder.onerror = () => {
            stopStreamTracks();
            controller.mediaRecorder = null;
            emit({
              recording: false,
              finished: true,
              audioBase64: "",
              error: "Recording stopped unexpectedly. Please try again.",
              captureId,
            });
          };

          recorder.onstop = async () => {
            stopStreamTracks();
            const chunks = controller.chunks.slice();
            controller.chunks = [];
            controller.mediaRecorder = null;

            const rawBlob = new Blob(chunks, { type: recorder.mimeType || "audio/webm" });
            if (!chunks.length || rawBlob.size < 256) {
              emit({
                recording: false,
                finished: true,
                audioBase64: "",
                error: "No speech was captured. Speak clearly before clicking Stop recording.",
                captureId,
              });
              return;
            }

            try {
              const audioBase64 = await encodeMonoWav16k(rawBlob);
              emit({
                recording: false,
                finished: true,
                audioBase64,
                error: "",
                captureId,
              });
            } catch (convErr) {
              emit({
                recording: false,
                finished: true,
                audioBase64: "",
                error: `Could not process recorded audio: ${convErr?.message || convErr}`,
                captureId,
              });
            }
          };

          recorder.start(250);
          emit({
            recording: true,
            finished: false,
            audioBase64: "",
            error: "",
            captureId,
          });
          controller.tickTimer = setInterval(syncButton, 500);
        } catch (err) {
          stopStreamTracks();
          controller.mediaRecorder = null;
          emit({
            recording: false,
            finished: true,
            audioBase64: "",
            error: friendlyMicError(err),
            captureId,
          });
        }
      };

      const stopRecording = () => {
        if (!controller.capture.recording) return;
        emit({
          recording: false,
          finished: false,
          audioBase64: "",
          error: "",
          captureId: controller.captureId,
        });
        if (controller.mediaRecorder && controller.mediaRecorder.state !== "inactive") {
          try {
            controller.mediaRecorder.stop();
          } catch (_) {
            stopStreamTracks();
            controller.mediaRecorder = null;
            emit({
              recording: false,
              finished: true,
              audioBase64: "",
              error: "Could not finalize the microphone recording.",
              captureId: controller.captureId,
            });
          }
        } else {
          stopStreamTracks();
          emit({
            recording: false,
            finished: true,
            audioBase64: "",
            error: "",
            captureId: controller.captureId,
          });
        }
      };

      const onClick = () => {
        if (controller.capture.recording) {
          stopRecording();
        } else {
          startRecording();
        }
      };

      if (controller.cleanupListeners) controller.cleanupListeners();
      button.addEventListener("click", onClick);
      controller.cleanupListeners = () => {
        button.removeEventListener("click", onClick);
      };
      syncButton();

      if (data?.forceStop && controller.capture.recording) {
        stopRecording();
      }

      return () => {
        if (controller.cleanupListeners) controller.cleanupListeners();
        queueMicrotask(() => {
          if (!parentElement.isConnected && controller.capture.recording) {
            stopRecording();
          }
        });
      };
    }
    """,
)


def browser_recorder_button(*, key, disabled=False, force_stop=False):
    """Render browser MediaRecorder Start/Stop recording control returning base64 WAV audio."""
    component_state = st.session_state.get(key, {})
    return _BROWSER_RECORDER(
        key=key,
        data={
            "disabled": bool(disabled),
            "forceStop": bool(force_stop),
            "capture": component_state.get("capture", {
                "recording": False,
                "finished": True,
                "audioBase64": "",
                "error": "",
                "captureId": "",
            }),
        },
        default={
            "capture": {
                "recording": False,
                "finished": True,
                "audioBase64": "",
                "error": "",
                "captureId": "",
            }
        },
        on_capture_change=lambda: None,
        width="stretch",
        height=48,
    )
