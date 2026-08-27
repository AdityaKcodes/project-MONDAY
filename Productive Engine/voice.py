# voice.py (Gold Master)
from gtts import gTTS
from playsound import playsound
import os
import time
import speech_recognition as sr

def speak(text, is_speaking_event):
    if not text: return
    try:
        is_speaking_event.set()
        # print(f"MONDAY: {text}")
        
        tts = gTTS(text=text, lang='en', slow=False)
        speech_file = "temp_speech.mp3"
        tts.save(speech_file)
        playsound(speech_file)
        os.remove(speech_file)
        time.sleep(1) 
        
    except Exception as e:
        print(f"Error in gTTS speech module: {e}")
    finally:
        is_speaking_event.clear()

def listen_for_command():
    """Listens for a command."""
    r = sr.Recognizer()
    with sr.Microphone() as source:
        # print("\nListening...")
        r.pause_threshold = 1
        r.adjust_for_ambient_noise(source)
        try:
            audio = r.listen(source, timeout=5, phrase_time_limit=5)
        except sr.WaitTimeoutError:
            return None 

    try:
        # print("Recognizing...")
        command = r.recognize_google(audio, language='en-in')
        # print(f"User said: {command}")
        return command.lower()
    except sr.UnknownValueError:
        return None 
    except sr.RequestError:
        print("Speech service down.")
        return None
    except Exception as e:
        print(f"Error in listener: {e}")
        return None
    
    # --- SELF-TEST BLOCK ---
if __name__ == "__main__":
    import threading
    print("--- VOICE MODULE TESTBENCH ---")
    test_event = threading.Event()
    
    speak("Voice module diagnostics initialized. Please say a test phrase.", test_event)
    test_result = listen_for_command()
    
    if test_result:
        speak(f"I heard you say: {test_result}", test_event)
    else:
        print("Test failed: No audio detected.")