
import json
import ollama

def configure_brain():
    """Wakes up the local LLM."""
    # print("DEBUG: Connecting to Local Ollama Network...")
    try:
        ollama.list()
        # print("DEBUG: Local Brain Online. Model: Phi-3.")
    except Exception as e:
        raise ValueError(f"Ollama is not running. Please start Ollama. Details: {e}")

def get_intent(user_command, history):
    """
    Uses the Local Phi-3 model with STRICT JSON enforcement.
    """
    prompt = f"""
    You are the central routing engine for the MONDAY AI assistant.
    You MUST respond with a valid, raw JSON object. Do not use markdown formatting. Do not write code.
    
    Format required: {{"action": "action_name", "query": "search terms or data"}}

    AVAILABLE ACTIONS:
    "search_youtube" - For searching YouTube videos.
    "search_web" - For googling or web searches.
    "get_weather" - Provide ONLY the exact City name in the query. Do not add the country. Example: 'Noida'
    "get_top_headlines" - ONLY for general country news. Provide a 2-letter country code ('in', 'us').
    "search_news_topic" - Use this for local city news or specific topics. Example: 'Noida' or 'Technology'.
    "lock_screen" - To lock the computer screen.
    "open_notepad" - To open notepad.
    "remember" - Format query exactly as 'key:value'. Example: 'my name:Aditya'
    "recall" - Provide the exact key to recall. Example: 'my name'
    "help" - If the user asks what you can do.
    "system_diagnostic" - For system status.
    "chat" - For casual conversation. Put your conversational reply in the query.
    "unknown" - If the request doesn't fit any action.

    CONVERSATION HISTORY:
    {history}
    """
    
    try:
        
        response = ollama.chat(model='phi3', messages=[
            {'role': 'system', 'content': prompt},
            {'role': 'user', 'content': user_command}
        ], format='json', options={'temperature': 0.0})
        
        raw_text = response['message']['content'].strip()
        # print(f"DEBUG: Raw JSON from Local AI: '{raw_text}'")
        return json.loads(raw_text)
        
        
        # forced JSON format, 
            
    except Exception as e:
        print(f"ERROR: Local Brain failed. Details: {e}")
        return {"action": "unknown", "query": ""}


if __name__ == '__main__':
    try:
        configure_brain()
        print("Local Brain Test Mode Initialized. Type 'exit' to quit.")
        dummy_history = []
        while True:
            command = input("\nEnter your command: ")
            if command.lower() == 'exit':
                break
            intent = get_intent(command, dummy_history)
            # print(f"--> Detected Intent: {intent}")
    except ValueError as e:
        print(f"FATAL ERROR: {e}")