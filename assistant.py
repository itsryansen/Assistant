import numpy as np
import sounddevice as sd
import threading
import commands
import ollama
from faster_whisper import WhisperModel
from piper_tts import PiperVoice
from pynput import mouse

RATE = 16000
whisper = whisper = WhisperModel("models/base.en", device="cpu", compute_type="int8", local_files_only=True)
voice = PiperVoice.load("en_GB-alba-medium.onnx")
history = [{"role": "system", "content":
            "You are a voice assistant. Answer in one or two short sentences, no markdown."}]

def record():
    chunks = []
    start_event = threading.Event()
    stop_event = threading.Event()

    def on_click(x, y, button, pressed):
        if button == mouse.Button.left:
            if pressed and not start_event.is_set():
                start_event.set()  # Button pressed down: start recording
            elif not pressed and start_event.is_set():
                stop_event.set()   # Button released: stop recording
                return False       # Close the listener

    def callback(data, frames, time, status):
        if start_event.is_set():
            chunks.append(data.copy())

    with mouse.Listener(on_click=on_click):
        print("\nHold Left Click to talk (Ctrl+C in terminal to quit)...")
        start_event.wait()  # Pauses script until you press down
        print("Recording... Release to send.")
        
        with sd.InputStream(samplerate=RATE, channels=1, dtype="float32", callback=callback):
            stop_event.wait()  # Keeps recording until you let go

    return np.concatenate(chunks).flatten() if chunks else np.zeros(0, dtype="float32")

def transcribe(audio):
    segments, _ = whisper.transcribe(audio, vad_filter=True)
    return " ".join(s.text.strip() for s in segments)

speak_lock = threading.Lock()

def speak(text):
    with speak_lock:
        for chunk in voice.synthesize(text):
            sd.play(chunk.audio_int16_array, chunk.sample_rate)
            sd.wait()

while True:
    # No input() needed here anymore; record() handles waiting for the hold
    text = transcribe(record())
    if not text:
        print("I didn't catch that.")
        continue
    print("You:", text)
    if commands.handle(text, speak):
        continue
    history.append({"role": "user", "content": text})
    reply = ollama.chat(model="phi4-mini", messages=history).message.content
    history.append({"role": "assistant", "content": reply})
    print("Assistant:", reply)
    speak(reply)
