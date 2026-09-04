# action.py (Gold Master Version)
from dotenv import load_dotenv 
import pyautogui, time, webbrowser, requests, os, json, uuid, datetime as dt
from google.auth.transport.requests import Request
from google.oauth2.credentials import Credentials
from google_auth_oauthlib.flow import InstalledAppFlow
from googleapiclient.discovery import build
from google.auth.exceptions import RefreshError
import psutil

pyautogui.PAUSE = 1
load_dotenv()

# --- API KEYS - PASTE YOUR KEYS HERE ---
# Be careful not to share this file publicly with your keys inside!
WEATHER_API_KEY = os.getenv("WEATHER_API_KEY")
NEWS_API_KEY = os.getenv("NEWS_API_KEY")

# --- MEMORY FUNCTIONS ---
def remember(key, value):
    try:
        # Create the file if it doesn't exist
        if not os.path.exists("memory.json"):
            with open("memory.json", "w") as f: json.dump({}, f)
        
        with open("memory.json", "r") as f: memory = json.load(f)
        memory[key.lower()] = value
        with open("memory.json", "w") as f: json.dump(memory, f, indent=2)
        return f"Okay, I've remembered that {key} is {value}."
    except Exception as e: return f"Sorry, I had trouble remembering that. Error: {e}"

def recall(key):
    try:
        with open("memory.json", "r") as f: memory = json.load(f)
        value = memory.get(key.lower())
        return f"I remember that {key} is {value}." if value else f"Sorry, I don't have a memory for '{key}'."
    except FileNotFoundError: return "Sorry, I don't have any memories yet."
    except Exception as e: return f"Sorry, I had trouble accessing my memory. Error: {e}"

# --- API TOOLS ---
def get_weather(location):
    if not WEATHER_API_KEY or "YOUR" in WEATHER_API_KEY: return "Weather API key not configured."
    # ... (Your existing get_weather function code is perfect, no changes needed)
    base_url = f"http://api.openweathermap.org/data/2.5/weather?q={location}&appid={WEATHER_API_KEY}&units=metric"
    try:
        response = requests.get(base_url)
        data = response.json()
        if data["cod"] == 200:
            return f"The current weather in {data['name']} is {data['weather'][0]['description']} with a temperature of {data['main']['temp']} degrees Celsius."
        else: return f"Sorry, I could not find the weather for {location}."
    except Exception as e: return "Sorry, I'm having trouble connecting to the weather service."

def get_top_headlines(country_input='in'):
    if not NEWS_API_KEY or "YOUR" in NEWS_API_KEY: return "News API key not configured."
    # ... (This logic is to create the function if you don't have it)
    country_map = {"usa": "us", "india": "in", "uk": "gb"}
    country_code = country_map.get(country_input.lower(), country_input)
    base_url = f"https://newsapi.org/v2/top-headlines?country={country_code}&apiKey={NEWS_API_KEY}&pageSize=5"
    try:
        response = requests.get(base_url); data = response.json()
        if data["status"] == "ok":
            articles = data["articles"]
            if not articles: return f"I couldn't find any top headlines for '{country_input}'."
            headlines = ["Here are the top headlines."] + [article['title'] for article in articles]
            return " ... ".join(headlines)
        else: return f"Sorry, API Error: {data.get('message')}"
    except Exception as e: return "Sorry, I'm having trouble connecting to the news service."


def search_news_topic(topic):
    if not NEWS_API_KEY or "YOUR" in NEWS_API_KEY: return "News API key not configured."
    if not topic: return "You need to provide a topic to search for."
    # ... (Your existing search_news_topic function is perfect)
    base_url = f"https://newsapi.org/v2/everything?q={topic}&apiKey={NEWS_API_KEY}&pageSize=5&sortBy=relevancy"
    try:
        response = requests.get(base_url); data = response.json()
        if data["status"] == "ok":
            articles = data["articles"]
            if not articles: return f"I couldn't find any articles about '{topic}'."
            headlines = [f"Here are some articles about {topic}."] + [article['title'] for article in articles]
            return " ... ".join(headlines)
        else: return f"Sorry, API Error: {data.get('message')}"
    except Exception as e: return "Sorry, I'm having trouble connecting to the news service."

# --- GOOGLE CALENDAR TOOLS ---
# (Your _get_calendar_service, get_calendar_events, and create_calendar_event functions are perfect.
# Copy them here without any changes.)

#minor starters
def amizone():
    webbrowser.open("https://s.amizone.net")
    return "Opening the Amizone portal."

def gemini():
    webbrowser.open("https://gemini.google.com")
    return "Opening Gemini."

def lock_screen():
    pyautogui.hotkey('win', 'l')
    return "Screen locked."

def close_window():
    pyautogui.hotkey('alt', 'f4')
    return "Closed the active window."

def open_notepad(titled=""):
    pyautogui.hotkey('win', 'r')
    pyautogui.typewrite('notepad')
    pyautogui.press('enter')
    time.sleep(1)
    if titled:
        pyautogui.typewrite(titled)
    return "Notepad is open and ready."
# major
def search_web(search):
    if not search:
        webbrowser.open("https://www.google.com")
        return "Opening Google."
    webbrowser.open(f"https://search.brave.com/search?q={search.replace(' ', '+')}")
    return f"Searching the web for {search}."

def search_youtube(search):
    if not search: return "What would you like to search for on YouTube?"
    webbrowser.open(f"https://www.youtube.com/results?search_query={search.replace(' ', '+')}")
    return f"Searching YouTube for {search}."
def system_diagnostic():
    """Reads live hardware telemetry."""
    cpu_usage = psutil.cpu_percent(interval=0.5)
    ram = psutil.virtual_memory()
    ram_usage = ram.percent
    ram_gb = round(ram.used / (1024**3), 1)
    total_ram_gb = round(ram.total / (1024**3), 1)
    
    # Custom hardware mapping 
    report = (
        f"Intel Core i5 13th Gen utilization is at {cpu_usage}%. "
        f"Memory pressure is at {ram_usage}%, using {ram_gb} out of {total_ram_gb} gigabytes. "
    )
    
    if cpu_usage > 85 or ram_usage > 85:
        report += "Warning: System is under heavy load. I advise caution before spinning up heavy compilation tasks."
    else:
        report += "All local systems are operating efficiently. Core routing engine is stable."
        
    return report

def get_help():
    return "I can search the web and YouTube, fetch the weather and news, control your windows, open Amizone, take notes, and remember things for you. Just ask."

# def system_diagnostic():
#     return "All local systems are operating at peak efficiency. The core routing engine is stable."

# --- SELF-TEST BLOCK ---
if __name__ == "__main__":
    print("--- ACTION MODULE TESTBENCH ---")
    print(f"Diagnostic: {system_diagnostic()}")
    print(f"Help: {get_help()}")