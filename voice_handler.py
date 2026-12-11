import ctypes
import io
import os
import queue
import subprocess
import sys
import threading
import time
import uuid
import wave
from pathlib import Path

import speech_recognition as sr

try:
    import winsound
except ImportError:
    winsound = None

try:
    import pyaudio
except ImportError:
    pyaudio = None


_REAL_WINSOUND = winsound
_BASE_DIR = Path(__file__).resolve().parent
_TTS_LOCK = threading.Lock()
_TRAILING_SILENCE_SECONDS = 0.18

# Piper voice models
VOICE_MODELS = {
    "Male": "en_US-ryan-high.onnx",
    "Female": "en_US-amy-medium.onnx"
}


class _WinMciAudioPlayer:
    """Single-thread Windows MCI player that tracks true hardware playback completion."""

    def __init__(self):
        self._winmm = ctypes.windll.winmm
        self._cmd_q = queue.Queue()
        self._lock = threading.Lock()
        self._playing = False
        self._playback_id = None
        self._thread = threading.Thread(
            target=self._worker_loop,
            name="skillora-mci-audio",
            daemon=True
        )
        self._thread.start()

    def _mci(self, cmd):
        buf = ctypes.create_unicode_buffer(256)
        err = self._winmm.mciSendStringW(cmd, buf, 255, 0)
        return err, buf.value

    def _worker_loop(self):
        alias = "skillora_tts_audio"
        active_id = None
        while True:
            try:
                timeout = 0.05 if active_id is not None else None
                cmd, payload, done_evt = self._cmd_q.get(timeout=timeout)
            except queue.Empty:
                cmd, payload, done_evt = ("poll", None, None)

            if cmd == "play":
                wav_path, playback_id = payload
                result = (False, "Could not start audio playback.")
                if active_id is not None:
                    self._mci(f"stop {alias}")
                    self._mci(f"close {alias}")
                    active_id = None

                err_open, _ = self._mci(f'open "{wav_path}" type waveaudio alias {alias}')
                if err_open == 0:
                    err_play, _ = self._mci(f"play {alias}")
                    if err_play == 0:
                        active_id = playback_id
                        with self._lock:
                            self._playing = True
                            self._playback_id = playback_id
                        result = (True, None)
                    else:
                        self._mci(f"close {alias}")
                        result = (False, f"MCI play failed (code {err_play}).")
                else:
                    result = (False, f"MCI open failed (code {err_open}).")

                if not result[0]:
                    with self._lock:
                        self._playing = False
                        self._playback_id = None
                if done_evt is not None:
                    done_evt["result"] = result
                    done_evt["event"].set()

            elif cmd == "stop":
                if active_id is not None:
                    self._mci(f"stop {alias}")
                    self._mci(f"close {alias}")
                    active_id = None
                with self._lock:
                    self._playing = False
                    self._playback_id = None
                if done_evt is not None:
                    done_evt["event"].set()

            elif cmd == "poll" and active_id is not None:
                err, mode = self._mci(f"status {alias} mode")
                if err != 0 or mode != "playing":
                    self._mci(f"close {alias}")
                    active_id = None
                    with self._lock:
                        self._playing = False
                        self._playback_id = None

    def play(self, wav_path, playback_id):
        done = {"event": threading.Event(), "result": (False, "Audio player timed out.")}
        self._cmd_q.put(("play", (wav_path, playback_id), done))
        done["event"].wait(timeout=3.0)
        return done["result"]

    def stop(self):
        done = {"event": threading.Event()}
        self._cmd_q.put(("stop", None, done))
        done["event"].wait(timeout=2.0)

    def is_playing(self, playback_id=None):
        with self._lock:
            if not self._playing:
                return False
            if playback_id is None:
                return True
            return self._playback_id == playback_id

    def active_id(self):
        with self._lock:
            return self._playback_id if self._playing else None


_MCI_PLAYER = None
_ACTIVE_PLAYBACK_LOCK = threading.Lock()
_ACTIVE_PLAYBACK_ID = None
_ACTIVE_PLAYBACK_ENDS_AT = None


def _get_mci_player():
    global _MCI_PLAYER
    if _MCI_PLAYER is None and hasattr(ctypes, "windll") and winsound is _REAL_WINSOUND and winsound is not None:
        _MCI_PLAYER = _WinMciAudioPlayer()
    return _MCI_PLAYER


def _append_trailing_silence(wav_path, silence_seconds=_TRAILING_SILENCE_SECONDS):
    """Append a brief silent tail so audio drivers flush the final phoneme cleanly."""
    if silence_seconds <= 0:
        return
    with wave.open(str(wav_path), "rb") as reader:
        params = reader.getparams()
        frames = reader.readframes(reader.getnframes())

    extra_frames = int(params.framerate * silence_seconds)
    if extra_frames <= 0:
        return
    silence_bytes = b"\x00" * (extra_frames * params.nchannels * params.sampwidth)
    with wave.open(str(wav_path), "wb") as writer:
        writer.setparams(params)
        writer.writeframes(frames + silence_bytes)


def _stop_all_audio():
    global _ACTIVE_PLAYBACK_ID, _ACTIVE_PLAYBACK_ENDS_AT
    player = _get_mci_player()
    if player is not None:
        player.stop()
    if winsound is not None:
        winsound.PlaySound(None, 0)
    with _ACTIVE_PLAYBACK_LOCK:
        _ACTIVE_PLAYBACK_ID = None
        _ACTIVE_PLAYBACK_ENDS_AT = None


def _generate_speech_file(text, voice):
    if winsound is None:
        return None, "Speech Error: local audio playback is not available on this server."

    cleaned_text = str(text or "").strip()
    if not cleaned_text:
        return None, "Speech Error: No question text is available to read."

    model = VOICE_MODELS.get(voice, VOICE_MODELS["Male"])
    model_path = _BASE_DIR / model
    output_file = _BASE_DIR / "question_audio.wav"

    if not model_path.exists():
        return None, f"Speech Error: Voice model not found: {model}"

    with _TTS_LOCK:
        try:
            # Stop and release any active playback handle before overwriting question_audio.wav.
            _stop_all_audio()
            subprocess.run(
                [
                    sys.executable, "-m", "piper",
                    "-m", str(model_path),
                    "-f", str(output_file),
                    "--length-scale", "1.15"
                ],
                input=cleaned_text,
                text=True,
                check=True,
                capture_output=True
            )
            _append_trailing_silence(output_file)
            return str(output_file), None
        except subprocess.CalledProcessError as error:
            detail = (error.stderr or error.stdout or str(error)).strip()
            return None, f"Speech Error: Could not generate audio ({detail})"
        except Exception as error:
            return None, f"Speech Error: {error}"


def speak_text(text, voice="Male"):
    output_file, error = _generate_speech_file(text, voice)
    if error:
        return error

    try:
        winsound.PlaySound(output_file, winsound.SND_FILENAME)
        return "Speech completed successfully."
    except Exception as error:
        return f"Speech Error: {error}"


def start_speaking(text, voice="Male"):
    """Play Piper audio asynchronously and return its WAV duration in seconds."""
    global _ACTIVE_PLAYBACK_ID, _ACTIVE_PLAYBACK_ENDS_AT

    output_file, error = _generate_speech_file(text, voice)
    if error:
        return error

    try:
        with wave.open(output_file, "rb") as audio_file:
            frame_rate = audio_file.getframerate()
            duration = audio_file.getnframes() / frame_rate if frame_rate else 0

        if duration <= 0:
            return "Speech Error: The generated audio has no playable duration."

        playback_id = uuid.uuid4().hex
        player = _get_mci_player()
        if player is not None:
            ok, mci_err = player.play(output_file, playback_id)
            if ok:
                with _ACTIVE_PLAYBACK_LOCK:
                    _ACTIVE_PLAYBACK_ID = playback_id
                    _ACTIVE_PLAYBACK_ENDS_AT = None
                return duration
            # Fall back to winsound async if MCI fails on this device.
            winsound.PlaySound(None, 0)
            winsound.PlaySound(
                output_file,
                winsound.SND_FILENAME | winsound.SND_ASYNC
            )
            with _ACTIVE_PLAYBACK_LOCK:
                _ACTIVE_PLAYBACK_ID = playback_id
                _ACTIVE_PLAYBACK_ENDS_AT = time.time() + duration + 0.65
            return duration

        winsound.PlaySound(None, 0)
        winsound.PlaySound(
            output_file,
            winsound.SND_FILENAME | winsound.SND_ASYNC
        )
        with _ACTIVE_PLAYBACK_LOCK:
            _ACTIVE_PLAYBACK_ID = playback_id
            _ACTIVE_PLAYBACK_ENDS_AT = time.time() + duration
        return duration
    except Exception as error:
        return f"Speech Error: {error}"


def get_active_playback_id():
    """Return the active playback ID if audio is currently playing, else None."""
    if not is_speaking():
        return None
    player = _get_mci_player()
    if player is not None:
        pid = player.active_id()
        if pid is not None:
            return pid
    with _ACTIVE_PLAYBACK_LOCK:
        return _ACTIVE_PLAYBACK_ID


def is_speaking(playback_id=None):
    """Return True only while audio playback is genuinely active."""
    player = _get_mci_player()
    if player is not None:
        if player.is_playing(playback_id):
            return True
    with _ACTIVE_PLAYBACK_LOCK:
        if _ACTIVE_PLAYBACK_ID is None:
            return False
        if playback_id is not None and _ACTIVE_PLAYBACK_ID != playback_id:
            return False
        if _ACTIVE_PLAYBACK_ENDS_AT is None:
            return False
        return time.time() < _ACTIVE_PLAYBACK_ENDS_AT


def stop_speaking():
    """Stop any currently playing Windows waveform audio immediately."""
    if winsound is None:
        return "Speech Error: local audio playback is not available on this server."

    try:
        _stop_all_audio()
        return None
    except Exception as error:
        return f"Speech Error: {error}"


def start_recording():

    try:
        if pyaudio is None:
            return "ERROR: PyAudio is not installed. Use Hold to speak or install PyAudio for Start/Stop recording."

        audio = pyaudio.PyAudio()
        frames = []

        sample_rate = 16000
        channels = 1
        chunk = 1024

        def callback(in_data, frame_count, time_info, status):
            frames.append(in_data)
            return (None, pyaudio.paContinue)

        stream = audio.open(
            format=pyaudio.paInt16,
            channels=channels,
            rate=sample_rate,
            input=True,
            frames_per_buffer=chunk,
            stream_callback=callback
        )

        stream.start_stream()

        return {
            "audio": audio,
            "stream": stream,
            "frames": frames,
            "sample_rate": sample_rate
        }

    except Exception as error:
        return f"ERROR: Could not start microphone: {error}"


def stop_recording(recording):

    try:
        if pyaudio is None:
            return "ERROR: PyAudio is not installed."

        stream = recording["stream"]
        audio = recording["audio"]
        frames = recording["frames"]

        if stream.is_active():
            stream.stop_stream()

        stream.close()
        audio.terminate()

        if not frames:
            return "ERROR: No speech was recorded. Please try again."

        raw_audio = b"".join(frames)

        recognizer = sr.Recognizer()

        recorded_audio = sr.AudioData(
            raw_audio,
            recording["sample_rate"],
            2
        )

        answer = recognizer.recognize_google(
            recorded_audio,
            language="en-IN"
        )

        return answer

    except sr.UnknownValueError:
        return "ERROR: Could not understand your speech. Please try again."

    except sr.RequestError as error:
        return f"ERROR: Speech recognition service unavailable: {error}"

    except Exception as error:
        return f"ERROR: {error}"


def transcribe_wav_bytes(wav_bytes, language="en-IN"):
    """Transcribe browser-captured PCM WAV bytes using SpeechRecognition without temp files."""
    if not wav_bytes or len(wav_bytes) < 64:
        return "ERROR: No speech was recorded. Please try again."

    try:
        recognizer = sr.Recognizer()
        with sr.AudioFile(io.BytesIO(wav_bytes)) as source:
            recorded_audio = recognizer.record(source)
        answer = (recognizer.recognize_google(recorded_audio, language=language) or "").strip()
        if not answer:
            return "ERROR: Could not understand your speech. Please try again."
        return answer
    except sr.UnknownValueError:
        return "ERROR: Could not understand your speech. Please try again."
    except sr.RequestError as error:
        return f"ERROR: Speech recognition service unavailable: {error}"
    except Exception as error:
        return f"ERROR: Could not transcribe audio: {error}"
