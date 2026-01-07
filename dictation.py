"""
dictation.py
Mini dictation/transcription tool.
Supports two modes:
  - online: uses Google Web Speech via SpeechRecognition (internet required)
  - offline: uses VOSK (if installed and model provided)

Usage:
  python dictation.py          # interactive prompts
"""

import os
import time
import datetime
import argparse
import sys
import speech_recognition as sr

# ---------- Config ----------
DEFAULT_OUTPUT = "transcript.txt"
LANG = "en-US"   # language code for recognizer
ADJUST_DURATION = 1.5   # seconds to adjust for ambient noise (increased for better calibration)
PHRASE_TIME_LIMIT = 30  # seconds or None (None => unlimited until pause) - max 15 seconds per phrase
SILENCE_TIMEOUT = 10    # listen() timeout: seconds to wait for phrase start (increased to 10)
# ----------------------------

def make_output_file(base="transcript"):
    ts = datetime.datetime.now().strftime("%Y%m%d_%H%M%S")
    return f"{base}_{ts}.txt"


def timestamp():
    return datetime.datetime.now().strftime("%Y-%m-%d %H:%M:%S")

def append_line(path, text):
    with open(path, "a", encoding="utf-8") as f:
        f.write(text + "\n")

def list_mics():
    print("Available microphones:")
    for i, name in enumerate(sr.Microphone.list_microphone_names()):
        print(f"  {i}: {name}")

def choose_mic(device_index=None):
    if device_index is None:
        return sr.Microphone()  # default
    return sr.Microphone(device_index=device_index)

def recognize_with_google(recognizer, audio):
    # online Google Web Speech API (no key required, but rate-limited)
    # Try with different language settings and show more debug info
    try:
        text = recognizer.recognize_google(audio, language=LANG)
        return text
    except sr.UnknownValueError as e:
        # Re-raise so caller knows it's a recognition issue
        raise sr.UnknownValueError("Google could not understand audio") from e
    except Exception as e:
        raise

def recognize_with_vosk(recognizer, audio, vosk_model_path):
    # uses SpeechRecognition's recognize_vosk (available if vosk installed)
    # speech_recognition will pass raw audio to vosk
    # ensure vosk model is downloaded and path provided
    return recognizer.recognize_vosk(audio, model=vosk_model_path)

def run_dictation(mode="google", vosk_model_path=None, output_file=None, mic_index=None):
    r = sr.Recognizer()
    # Adjust for better audio capture
    r.energy_threshold = 500  # Sensitive to quiet speech
    r.dynamic_energy_threshold = True  # Auto-adjust
    r.pause_threshold = 0.8  # Wait 0.8s of silence before ending phrase
    
    mic = choose_mic(mic_index)
    mic_name = sr.Microphone.list_microphone_names()[mic_index] if mic_index is not None else "Default"

    # Always create a new timestamped transcript file for each run.
    # If user provided `--out`, use that as the base name and append a timestamp.
    if output_file:
        base = os.path.splitext(os.path.basename(output_file))[0]
        output_file = make_output_file(base)
    else:
        output_file = make_output_file("transcript")
    print(f"Transcripts will be written to: {output_file}")
    print(f"Using microphone: {mic_name}")
    print("Press Ctrl+C to stop.\n")

    # Test microphone connection
    try:
        with mic as source:
            print("🔊 Calibrating microphone...")
            print("   (Please be quiet for 2 seconds)")
            r.adjust_for_ambient_noise(source, duration=ADJUST_DURATION)
            print(f"✓ Microphone calibrated!")
            print(f"   Energy threshold: {r.energy_threshold:.1f}")
            print(f"   Pause threshold: {r.pause_threshold}s")
            print("   Ready! Speak now...\n")
    except Exception as e:
        print(f"❌ Error with microphone: {e}")
        print("   Try using --list-mics to find the correct microphone index.")
        return

    try:
        attempt = 0
        while True:
            attempt += 1
            with mic as source:
                print(f"🎤 Listening (attempt #{attempt})... speak clearly into the microphone")
                try:
                    audio = r.listen(source, timeout=SILENCE_TIMEOUT, phrase_time_limit=PHRASE_TIME_LIMIT)
                    print(f"   ✓ Captured {len(audio.frame_data)} bytes of audio")
                except sr.WaitTimeoutError:
                    print("   ⏱️  No speech detected. Try again...\n")
                    continue
                except Exception as e:
                    print(f"   ❌ Listening error: {e}\n")
                    continue

            # Try recognition
            try:
                if mode == "google":
                    print("   🔍 Sending to Google Speech API...")
                    text = recognize_with_google(r, audio)
                elif mode == "vosk":
                    if not vosk_model_path:
                        print("VOSK model path not provided. Skipping.")
                        continue
                    text = recognize_with_vosk(r, audio, vosk_model_path)
                else:
                    print("Unsupported mode:", mode)
                    break

                # Clean up text a little
                text = text.strip()
                if not text:
                    print("   ⚠️  Got empty response. Try again...\n")
                    continue

                out_line = f"[{timestamp()}] {text}"
                print(f"   ✓✓✓ RECOGNIZED: {text}\n")
                append_line(output_file, out_line)

            except sr.UnknownValueError:
                print("   ❌ Could not understand audio.")
                print("      Tip: Speak more clearly or louder\n")
            except sr.RequestError as e:
                print(f"   ❌ Network/API error: {str(e)}")
                print("      Check your internet connection\n")
            except Exception as e:
                print(f"   ❌ Error: {str(e)}\n")

    except KeyboardInterrupt:
        print("\n\n👋 Stopped by user. Exiting.")
        print(f"✓ Transcript saved to: {os.path.abspath(output_file)}")
    except Exception as e:
        print(f"Fatal error: {str(e)}")
        raise

if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Mini dictation tool")
    parser.add_argument("--mode", choices=["google", "vosk"], default="google", help="ASR mode")
    parser.add_argument("--vosk-model", default=None, help="Path to VOSK model (required for vosk)")
    parser.add_argument("--out", default=None, help="Output transcript file name")
    parser.add_argument("--mic", type=int, default=None, help="Microphone device index (optional)")
    parser.add_argument("--list-mics", action="store_true", help="List microphones and exit")
    args = parser.parse_args()

    if args.list_mics:
        list_mics()
        sys.exit(0)

    if args.mode == "vosk" and not args.vosk_model:
        print("VOSK mode selected but --vosk-model not provided. Provide path to model and try again.")
        sys.exit(1)

    run_dictation(mode=args.mode, vosk_model_path=args.vosk_model, output_file=args.out, mic_index=args.mic)
