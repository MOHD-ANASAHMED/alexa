import pyttsx3
import vosk
import sounddevice as sd
import queue
import json
import threading
import time

# TTS setup
engine = pyttsx3.init()
voices = engine.getProperty("voices")
if len(voices) > 1:
    engine.setProperty("voice", voices[1].id)

def talk(text):
    engine.say(text)
    engine.runAndWait()

# VOSK setup
try:
    model = vosk.Model(r"model\vosk-model-small-en-us-0.15")  # path to extracted model directory
except Exception as e:
    print("Failed to load VOSK model. Ensure you've downloaded and extracted it into './model'.")
    raise

q = queue.Queue()

def audio_callback(indata, frames, time_info, status):
    if status:
        print("Audio status:", status)
    q.put(bytes(indata))

def take_command(timeout=8):
    rec = vosk.KaldiRecognizer(model, 16000)
    with sd.RawInputStream(samplerate=16000, blocksize=8000, dtype='int16',
                           channels=1, callback=audio_callback):
        print("Listening (say 'Alexa' + command)...")
        start = time.time()
        captured = ""
        while True:
            if not q.empty():
                data = q.get()
                if rec.AcceptWaveform(data):
                    res = json.loads(rec.Result())
                    text = res.get("text", "").lower()
                    if text:
                        print("Recognized chunk:", text)
                        captured += " " + text
                        # simple wake word check
                        if "alexa" in captured:
                            # strip wake word
                            cmd = captured.replace("alexa", "").strip()
                            return cmd
                else:
                    partial = json.loads(rec.PartialResult()).get("partial", "")

            if time.time() - start > timeout:
                break
    return ""

def run_alexa():
    command = take_command()
    print(f"Final command: '{command}'")
    if not command:
        talk("I didn't catch that. Please say Alexa and then your command.")
        return
    if command.startswith("play"):
        song = command.replace("play", "", 1).strip()
        if song:
            talk(f"Playing {song}")
            print(f"[DEBUG] Would play: {song}")
        else:
            talk("Which song should I play?")
    else:
        talk(f"You said: {command}")
        print(f"[DEBUG] Unhandled command: {command}")

if __name__ == "__main__":
    run_alexa()
