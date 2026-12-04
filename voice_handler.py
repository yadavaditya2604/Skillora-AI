import subprocess
import os
import sys

import speech_recognition as sr

try:
    import winsound
except ImportError:
    winsound = None

try:
    import pyaudio
except ImportError:
    pyaudio = None


# Piper voice models
VOICE_MODELS = {
    "Male": "en_US-ryan-high.onnx",
    "Female": "en_US-amy-medium.onnx"
}


def speak_text(text, voice="Male"):
    try:
        if winsound is None:
            return "Speech Error: local audio playback is not available on this server."

        model = VOICE_MODELS.get(voice, VOICE_MODELS["Male"])

        model_path = os.path.join(os.getcwd(), model)
        output_file = os.path.join(os.getcwd(), "question_audio.wav")

        if not os.path.exists(model_path):
            return f"Speech Error: Voice model not found: {model}"

        # Generate speech using Piper
        subprocess.run(
            [
                sys.executable, "-m", "piper",
                "-m", model_path,
                "-f", output_file,
                "--length-scale", "1.15"
            ],
            input=text,
            text=True,
            check=True,
            capture_output=True
        )

        # Play generated speech
        winsound.PlaySound(
            output_file,
            winsound.SND_FILENAME
        )

        return "Speech completed successfully."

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
