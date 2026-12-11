import streamlit as st


_BROWSER_SPEECH = st.components.v2.component(
    "skillora_browser_speech",
    html="""
    <div id="skillora-speech-bar">
      <button id="skillora-speech-action" type="button"></button>
      <span id="skillora-speech-status"></span>
    </div>
    """,
    css="""
    :host {
      display: block;
      width: 100%;
      font-family: "Inter", -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, sans-serif;
    }
    #skillora-speech-bar {
      display: flex;
      flex-wrap: wrap;
      align-items: center;
      gap: 10px;
      margin: 4px 0;
    }
    button {
      display: inline-flex;
      align-items: center;
      gap: 7px;
      height: 36px;
      padding: 0 14px;
      border-radius: 10px;
      border: 1px solid rgba(96, 165, 250, 0.36);
      background: rgba(30, 58, 138, 0.34);
      color: #e2e8f0;
      font-family: inherit;
      font-size: 13px;
      font-weight: 600;
      cursor: pointer;
      transition: background 150ms ease, border-color 150ms ease, transform 150ms ease;
    }
    button:hover:not(:disabled) {
      background: rgba(37, 99, 235, 0.45);
      border-color: rgba(147, 197, 253, 0.65);
      transform: translateY(-1px);
    }
    button.is-speaking {
      background: rgba(180, 83, 9, 0.35);
      border-color: rgba(251, 191, 36, 0.55);
      color: #fef3c7;
    }
    button.is-autoplay-prompt {
      background: linear-gradient(135deg, #2459a6, #3479d9);
      border-color: #60a5fa;
      color: #ffffff;
    }
    button:disabled {
      opacity: 0.5;
      cursor: not-allowed;
    }
    #skillora-speech-status {
      font-size: 12.5px;
      color: #94a3b8;
      line-height: 1.35;
    }
    #skillora-speech-status.is-warn {
      color: #fbbf24;
    }
    #skillora-speech-status.is-live {
      color: #93c5fd;
      font-weight: 500;
    }
    """,
    js="""
    export default function (component) {
      const { parentElement, setStateValue, data } = component;
      const btn = parentElement.querySelector("#skillora-speech-action");
      const statusEl = parentElement.querySelector("#skillora-speech-status");
      if (!btn || !statusEl) return;

      const controller = parentElement.__skilloraSpeechController ?? {
        handledAutoKey: "",
        lastReplayNonce: 0,
        lastStopNonce: 0,
        status: "idle",
        speaking: false,
        utterance: null,
        watchdog: null,
        emitState: null,
        cleanupListeners: null,
      };
      parentElement.__skilloraSpeechController = controller;

      const text = String(data?.text || "").trim();
      const voiceGender = String(data?.voiceGender || "Male");
      const audioEnabled = Boolean(data?.audioEnabled ?? true);
      const autoPlayKey = String(data?.autoPlayKey || "");
      const replayNonce = Number(data?.replayNonce || 0);
      const stopNonce = Number(data?.stopNonce || 0);
      const supportsSpeech = Boolean(
        typeof window !== "undefined"
        && "speechSynthesis" in window
        && typeof window.SpeechSynthesisUtterance !== "undefined"
      );

      const emit = (nextStatus, extra = {}) => {
        controller.status = nextStatus;
        const payload = {
          status: nextStatus,
          speaking: Boolean(extra.speaking),
          finished: Boolean(extra.finished),
          key: String(extra.key || autoPlayKey || ""),
          nonce: Number(extra.nonce ?? replayNonce),
          error: String(extra.error || ""),
        };
        setStateValue("playback", payload);
        renderUi();
      };

      const clearWatchdog = () => {
        if (controller.watchdog) {
          clearTimeout(controller.watchdog);
          controller.watchdog = null;
        }
      };

      const cancelSpeech = (nextStatus = "stopped") => {
        clearWatchdog();
        controller.utterance = null;
        controller.speaking = false;
        if (supportsSpeech) {
          try { window.speechSynthesis.cancel(); } catch (_) {}
        }
        if (nextStatus) {
          emit(nextStatus, { speaking: false, finished: true });
        }
      };

      const pickVoice = () => {
        if (!supportsSpeech) return null;
        const voices = window.speechSynthesis.getVoices() || [];
        const enVoices = voices.filter((v) => String(v.lang || "").toLowerCase().startsWith("en"));
        const pool = enVoices.length ? enVoices : voices;
        if (!pool.length) return null;

        const wantFemale = voiceGender.toLowerCase() === "female";
        const femaleHints = ["female", "amy", "aria", "jenny", "zira", "samantha", "victoria", "karen", "emma", "google us english"];
        const maleHints = ["male", "ryan", "guy", "david", "mark", "daniel", "alex", "christopher", "roger"];
        const hints = wantFemale ? femaleHints : maleHints;
        for (const hint of hints) {
          const found = pool.find((v) => v.name.toLowerCase().includes(hint));
          if (found) return found;
        }
        return pool[0];
      };

      const speakText = (fromUserGesture, triggerKey) => {
        if (!supportsSpeech) {
          emit("unsupported", {
            speaking: false,
            finished: true,
            error: "Browser speech synthesis is unavailable in this browser.",
          });
          return;
        }
        if (!text) {
          emit("idle", { speaking: false, finished: true });
          return;
        }

        clearWatchdog();
        try { window.speechSynthesis.cancel(); } catch (_) {}

        const utter = new window.SpeechSynthesisUtterance(text);
        utter.lang = "en-US";
        utter.rate = 0.98;
        utter.pitch = 1.0;
        const chosen = pickVoice();
        if (chosen) utter.voice = chosen;

        let started = false;
        let settled = false;
        controller.utterance = utter;
        controller.speaking = true;

        utter.onstart = () => {
          if (controller.utterance !== utter) return;
          started = true;
          clearWatchdog();
          emit("speaking", { speaking: true, finished: false, key: triggerKey });
        };

        utter.onend = () => {
          if (controller.utterance !== utter || settled) return;
          settled = true;
          clearWatchdog();
          controller.utterance = null;
          controller.speaking = false;
          emit("ended", { speaking: false, finished: true, key: triggerKey });
        };

        utter.onerror = (evt) => {
          if (controller.utterance !== utter || settled) return;
          settled = true;
          clearWatchdog();
          controller.utterance = null;
          controller.speaking = false;
          const errType = String(evt?.error || "");
          if (errType === "not-allowed" && !fromUserGesture) {
            emit("autoplay_blocked", {
              speaking: false,
              finished: true,
              key: triggerKey,
            });
          } else if (errType === "canceled" || errType === "interrupted") {
            emit("stopped", { speaking: false, finished: true, key: triggerKey });
          } else {
            emit("error", {
              speaking: false,
              finished: true,
              key: triggerKey,
              error: errType ? `Speech playback error: ${errType}` : "Speech playback failed.",
            });
          }
        };

        try {
          window.speechSynthesis.speak(utter);
          emit("speaking", { speaking: true, finished: false, key: triggerKey });
          if (!fromUserGesture) {
            controller.watchdog = setTimeout(() => {
              if (controller.utterance !== utter || settled || started) return;
              const activelySpeaking = Boolean(
                window.speechSynthesis.speaking || window.speechSynthesis.pending
              );
              if (!activelySpeaking) {
                settled = true;
                controller.utterance = null;
                controller.speaking = false;
                try { window.speechSynthesis.cancel(); } catch (_) {}
                emit("autoplay_blocked", {
                  speaking: false,
                  finished: true,
                  key: triggerKey,
                });
              }
            }, 650);
          }
        } catch (_) {
          controller.utterance = null;
          controller.speaking = false;
          emit(fromUserGesture ? "error" : "autoplay_blocked", {
            speaking: false,
            finished: true,
            key: triggerKey,
          });
        }
      };

      const renderUi = () => {
        btn.classList.remove("is-speaking", "is-autoplay-prompt");
        statusEl.classList.remove("is-warn", "is-live");

        if (!supportsSpeech) {
          btn.disabled = true;
          btn.textContent = "Speech unavailable";
          statusEl.classList.add("is-warn");
          statusEl.textContent = "Your browser does not support Web Speech synthesis. You can still read the question and respond below.";
          return;
        }

        if (controller.speaking) {
          btn.disabled = false;
          btn.classList.add("is-speaking");
          btn.textContent = "⏹ Stop reading question";
          statusEl.classList.add("is-live");
          statusEl.textContent = "Reading question aloud in your browser…";
          return;
        }

        if (!audioEnabled) {
          btn.disabled = false;
          btn.textContent = "▶ Read question aloud";
          statusEl.textContent = "Auto-read audio is muted. Click Read question aloud anytime.";
          return;
        }

        if (controller.status === "autoplay_blocked") {
          btn.disabled = false;
          btn.classList.add("is-autoplay-prompt");
          btn.textContent = "🔊 Click to play question audio";
          statusEl.classList.add("is-warn");
          statusEl.textContent = "Browser autoplay paused speech. Click once to enable audio playback.";
          return;
        }

        btn.disabled = false;
        btn.textContent = "🔁 Replay question";
        statusEl.textContent = "Browser voice ready · stops automatically on exit or next question.";
      };

      if (controller.cleanupListeners) controller.cleanupListeners();

      const onBtnClick = () => {
        if (controller.speaking) {
          cancelSpeech("stopped");
        } else {
          speakText(true, autoPlayKey || `manual-${Date.now()}`);
        }
      };
      const onPageHide = () => {
        if (supportsSpeech) {
          try { window.speechSynthesis.cancel(); } catch (_) {}
        }
      };
      btn.addEventListener("click", onBtnClick);
      window.addEventListener("pagehide", onPageHide);
      controller.cleanupListeners = () => {
        btn.removeEventListener("click", onBtnClick);
        window.removeEventListener("pagehide", onPageHide);
      };

      // Handle explicit stop / mute / new question / replay signals without repeating on reruns.
      if (stopNonce > controller.lastStopNonce) {
        controller.lastStopNonce = stopNonce;
        if (controller.speaking) {
          cancelSpeech("stopped");
        } else if (supportsSpeech) {
          try { window.speechSynthesis.cancel(); } catch (_) {}
        }
      } else if (!audioEnabled && controller.speaking) {
        cancelSpeech("muted");
      } else if (replayNonce > controller.lastReplayNonce) {
        controller.lastReplayNonce = replayNonce;
        speakText(true, `replay-${replayNonce}`);
      } else if (
        audioEnabled
        && autoPlayKey
        && autoPlayKey !== controller.handledAutoKey
      ) {
        controller.handledAutoKey = autoPlayKey;
        speakText(false, autoPlayKey);
      } else {
        renderUi();
      }

      return () => {
        if (controller.cleanupListeners) controller.cleanupListeners();
        // Cancel browser speech ONLY if component genuinely unmounted (exit/next page),
        // not during normal Streamlit fragment/widget reruns.
        queueMicrotask(() => {
          if (!parentElement.isConnected) {
            clearWatchdog();
            if (supportsSpeech) {
              try { window.speechSynthesis.cancel(); } catch (_) {}
            }
          }
        });
      };
    }
    """,
)


def browser_question_speech(
    *,
    key,
    text,
    voice_gender="Male",
    auto_play_key="",
    replay_nonce=0,
    stop_nonce=0,
    audio_enabled=True,
):
    """Render browser Web Speech API question reader with replay, stop, and autoplay handling."""
    return _BROWSER_SPEECH(
        key=key,
        data={
            "text": str(text or ""),
            "voiceGender": str(voice_gender or "Male"),
            "autoPlayKey": str(auto_play_key or ""),
            "replayNonce": int(replay_nonce or 0),
            "stopNonce": int(stop_nonce or 0),
            "audioEnabled": bool(audio_enabled),
        },
        default={
            "playback": {
                "status": "idle",
                "speaking": False,
                "finished": True,
                "key": "",
                "nonce": 0,
                "error": "",
            }
        },
        on_playback_change=lambda: None,
        width="stretch",
        height=46,
    )
