import streamlit as st


_HOLD_TO_SPEAK = st.components.v2.component(
    "skillora_hold_to_speak",
    html="""
    <button id="skillora-hold-button" type="button" aria-pressed="false">
      <svg viewBox="0 0 24 24" aria-hidden="true" focusable="false">
        <path d="M12 3a3 3 0 0 0-3 3v5a3 3 0 0 0 6 0V6a3 3 0 0 0-3-3Z" />
        <path d="M19 10v1a7 7 0 0 1-14 0v-1M12 18v3m-4 0h8" />
      </svg>
      <span>Hold to speak</span>
    </button>
    """,
    css="""
    :host { display: block; width: 100%; font-family: "Inter", -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, sans-serif; }
    button {
      align-items: center;
      background: linear-gradient(135deg, #2459A6, #3479D9);
      border: 1px solid #5B91DF;
      border-radius: 12px;
      box-shadow: 0 4px 14px rgba(37, 99, 235, .2);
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
      touch-action: none;
      user-select: none;
      width: 100%;
      transition: background 160ms ease, border-color 160ms ease,
        box-shadow 160ms ease, transform 160ms ease;
    }
    button:hover:not(:disabled) {
      background: linear-gradient(135deg, #2D69BD, #4B8DF0);
      border-color: #91B9F2;
      box-shadow: 0 8px 22px rgba(59, 130, 246, .34);
      transform: translateY(-2px);
    }
    button:focus-visible {
      outline: 3px solid rgba(96, 165, 250, .62);
      outline-offset: 2px;
    }
    button.is-held {
      background: linear-gradient(135deg, #8b2f46, #be4760);
      border-color: #f19aac;
      box-shadow: 0 0 0 3px rgba(225, 88, 117, .2);
      transform: translateY(1px);
    }
    button:disabled {
      cursor: not-allowed;
      filter: saturate(.45);
      opacity: .55;
    }
    svg { height: 19px; width: 19px; fill: none; stroke: currentColor;
      stroke-linecap: round; stroke-linejoin: round; stroke-width: 1.8; }
    @media (prefers-reduced-motion: reduce) {
      button { transition: none; }
    }
    """,
    js="""
    export default function (component) {
      const { parentElement, setStateValue, data } = component;
      const button = parentElement.querySelector("#skillora-hold-button");
      if (!button) return;

      const initialCapture = data?.capture ?? {
        holding: false, transcript: "", finished: true, error: "", captureId: ""
      };
      const controller = parentElement.__skilloraHoldController ?? {
        capture: initialCapture,
        recognition: null,
        committedTranscript: "",
        transcript: initialCapture.transcript ?? "",
        error: initialCapture.error ?? "",
        captureId: initialCapture.captureId ?? "",
        pointerId: null,
        manuallyStopped: false,
        cleanupListeners: null,
      };
      parentElement.__skilloraHoldController = controller;

      const isActiveInBrowser = Boolean(
        controller.recognition
        || controller.capture?.holding
        || controller.capture?.finished === false
      );
      const isResetFromPython = (
        !initialCapture.holding
        && initialCapture.finished !== false
        && !initialCapture.captureId
        && !initialCapture.transcript
        && !initialCapture.error
      );
      const isNewServerCapture = (
        Boolean(initialCapture.captureId)
        && initialCapture.captureId !== controller.captureId
        && (Boolean(initialCapture.transcript) || Boolean(initialCapture.error))
      );

      if (!isActiveInBrowser && (isResetFromPython || isNewServerCapture)) {
        controller.capture = initialCapture;
        controller.committedTranscript = "";
        controller.transcript = initialCapture.transcript ?? "";
        controller.error = initialCapture.error ?? "";
        controller.captureId = initialCapture.captureId ?? "";
      }
      controller.emit = (capture) => {
        controller.capture = capture;
        setStateValue("capture", capture);
        syncButton();
      };

      const syncButton = () => {
        const capture = controller.capture;
        const held = Boolean(capture.holding);
        button.disabled = Boolean(data?.disabled || data?.forceStop);
        button.classList.toggle("is-held", held);
        button.setAttribute("aria-pressed", String(held));
        button.setAttribute("aria-label", held ? "Release to stop speaking" : "Hold to speak");
        button.querySelector("span").textContent = held
          ? "Speak now · release to stop"
          : capture.finished === false
            ? "Transcribing your answer…"
            : "Hold to speak";
      };

      if (controller.cleanupListeners) controller.cleanupListeners();

      const startRecognition = () => {
        const Recognition = window.SpeechRecognition || window.webkitSpeechRecognition;
        if (!Recognition) {
          controller.error = "Hold to speak needs speech recognition in your browser. Try Chrome or Edge, or use Start/Stop recording.";
          controller.capture = {
            holding: false, transcript: "", finished: true,
            error: controller.error, captureId: controller.captureId
          };
          controller.emit(controller.capture);
          return;
        }

        const recognition = new Recognition();
        controller.recognition = recognition;
        recognition.lang = "en-IN";
        recognition.continuous = true;
        recognition.interimResults = true;
        recognition.onresult = (event) => {
          const finalParts = [];
          for (let index = 0; index < event.results.length; index += 1) {
            const item = event.results[index];
            if (item.isFinal) finalParts.push(item[0].transcript.trim());
          }
          const sessionFinal = finalParts.filter(Boolean).join(" ").trim();
          const combined = [controller.committedTranscript, sessionFinal]
            .filter(Boolean)
            .join(" ")
            .trim();
          if (combined) {
            controller.transcript = combined;
          }
        };
        recognition.onerror = (event) => {
          if (event.error === "aborted" || event.error === "no-speech") return;
          controller.error = event.error === "not-allowed" || event.error === "service-not-allowed"
            ? "Allow microphone access in your browser to use Hold to speak."
            : `Speech recognition error: ${event.error}`;
          controller.manuallyStopped = true;
          controller.emit({
            holding: false,
            transcript: controller.transcript,
            finished: true,
            error: controller.error,
            captureId: controller.captureId,
          });
        };
        recognition.onend = () => {
          if (controller.recognition !== recognition) return;
          if (controller.capture.holding && !controller.manuallyStopped && !controller.error) {
            controller.committedTranscript = controller.transcript;
            try {
              recognition.start();
              return;
            } catch (_) {
              controller.error = "Speech recognition stopped. Release the button and try again.";
            }
          }
          controller.recognition = null;
          controller.emit({
            holding: false,
            transcript: controller.transcript,
            finished: true,
            error: controller.error,
            captureId: controller.captureId,
          });
        };

        try {
          recognition.start();
        } catch (error) {
          controller.recognition = null;
          controller.error = "Could not start speech recognition. Check microphone permission and try again.";
          controller.emit({
            holding: false, transcript: "", finished: true,
            error: controller.error, captureId: controller.captureId
          });
        }
      };

      const start = (event) => {
        if (button.disabled || controller.capture.holding || controller.capture.finished === false) return;
        if (event.button !== undefined && event.button !== 0) return;
        event.preventDefault();
        controller.committedTranscript = "";
        controller.transcript = "";
        controller.error = "";
        controller.captureId = `${Date.now()}-${Math.random().toString(36).slice(2)}`;
        controller.manuallyStopped = false;
        controller.pointerId = event.pointerId ?? null;
        if (controller.pointerId !== null && button.setPointerCapture) {
          try { button.setPointerCapture(controller.pointerId); } catch (_) {}
        }
        controller.emit({
          holding: true, transcript: "", finished: false,
          error: "", captureId: controller.captureId
        });
        startRecognition();
      };

      const stop = (event) => {
        if (!controller.capture.holding) return;
        if (controller.pointerId !== null && event?.pointerId !== undefined &&
            event.pointerId !== controller.pointerId) return;
        controller.manuallyStopped = true;
        controller.pointerId = null;
        controller.emit({
          holding: false,
          transcript: controller.transcript,
          finished: false,
          error: "",
          captureId: controller.captureId,
        });
        if (controller.recognition) {
          try { controller.recognition.stop(); }
          catch (_) {
            controller.recognition = null;
            controller.emit({
              holding: false, transcript: controller.transcript, finished: true,
              error: "", captureId: controller.captureId
            });
          }
        } else {
          controller.emit({
            holding: false, transcript: controller.transcript, finished: true,
            error: "", captureId: controller.captureId
          });
        }
      };

      const onKeyDown = (event) => {
        if ((event.key === " " || event.key === "Enter") && !event.repeat) start(event);
      };
      const onKeyUp = (event) => {
        if (event.key === " " || event.key === "Enter") stop(event);
      };

      syncButton();
      const cleanupListeners = () => {
        button.removeEventListener("pointerdown", start);
        button.removeEventListener("keydown", onKeyDown);
        button.removeEventListener("keyup", onKeyUp);
        window.removeEventListener("pointerup", stop);
        window.removeEventListener("pointercancel", stop);
        window.removeEventListener("blur", stop);
      };
      controller.cleanupListeners = cleanupListeners;
      button.addEventListener("pointerdown", start);
      button.addEventListener("keydown", onKeyDown);
      button.addEventListener("keyup", onKeyUp);
      window.addEventListener("pointerup", stop);
      window.addEventListener("pointercancel", stop);
      window.addEventListener("blur", stop);

      if (data?.forceStop && controller.capture.holding) stop();

      return () => {
        cleanupListeners();
        if (controller.capture.holding) stop();
      };
    }
    """,
)


def hold_to_speak_button(*, key, disabled=False, force_stop=False):
    component_state = st.session_state.get(key, {})
    return _HOLD_TO_SPEAK(
        key=key,
        data={
            "disabled": bool(disabled),
            "forceStop": bool(force_stop),
            "capture": component_state.get("capture", {
                "holding": False,
                "transcript": "",
                "finished": True,
                "error": "",
                "captureId": "",
            }),
        },
        default={"capture": {
            "holding": False,
            "transcript": "",
            "finished": True,
            "error": "",
            "captureId": "",
        }},
        on_capture_change=lambda: None,
        width="stretch",
        height=48,
    )
