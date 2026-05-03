
import json
import ollama

def configure_brain():
    """Wakes up the local LLM."""
    print("DEBUG: Connecting to Local Ollama Network...")
    try:
        ollama.list()
        print("DEBUG: Local Brain Online. Model: Phi-3.")
    except Exception as e:
        raise ValueError(f"Ollama is not running. Please start Ollama. Details: {e}")

def get_intent(user_command, history):
    """
    Uses the Local Phi-3 model to parse commands.
    """
    prompt = f"""
    You are a hyper-specific command translator for the MONDAY AI assistant. Your ONLY function is to convert user text into a machine-readable format. YOU MUST ADHERE STRICTLY to the output format. DO NOT output only the action name.

    The required output format is a JSON string for complex commands, or a simple string 'action|query' for others.

    AVAILABLE ACTIONS:
    - Simple ('action|query'): "get_top_headlines", "search_news_topic", "get_weather", "search_web", "search_youtube", "amizone", "gemini", "lock_screen", "close_window", "open_notepad", "recall", "unknown".
    - Memory ('remember|key:value'): Use this to save a fact. Example: 'remember|my favorite game:Sekiro'.
    - Chat ('chat|response_text'): Use this action if the user is having casual conversation. Put your response in the query section.

    CRITICAL RULE: For simple commands, you must always include the '|' separator.
    - CORRECT: 'search_web|cyberpunk 2077'
    - INCORRECT: 'search_web'

    CONVERSATION HISTORY:
    {history}
    ---
    """
    
    try:
        # Pinging the new Phi-3 core with ZERO creativity
        response = ollama.chat(model='phi3', messages=[
            {'role': 'system', 'content': prompt},
            {'role': 'user', 'content': f'NEW USER COMMAND: "{user_command}"'}
        ], options={'temperature': 0.0})
        
        raw_text = response['message']['content'].strip()
        print(f"DEBUG: Raw response from Local AI: '{raw_text}'")
        
        if '{' in raw_text and '}' in raw_text:
            json_str = raw_text[raw_text.find('{') : raw_text.rfind('}')+1]
            try:
                return json.loads(json_str)
            except json.JSONDecodeError:
                return {"action": "unknown"}
        
        elif '|' in raw_text:
            parts = raw_text.split('|', 1)
            
            #PARSER
            action = parts[0].strip(" '\"\n\r")
            query = parts[1].strip(" '\"\n\r") if len(parts) > 1 else ""
            
            return {"action": action, "query": query}
        
        else:
            return {"action": "unknown"}
            
    except Exception as e:
        print(f"ERROR: Local Brain failed. Details: {e}")
        return {"action": "unknown"}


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
            print(f"--> Detected Intent: {intent}")
    except ValueError as e:
        print(f"FATAL ERROR: {e}")