import action as actions_module
import brain, voice, sys, threading, queue, time

def worker_thread(task_queue, history, is_speaking_event, system_busy_event):
    print("Worker thread started.")
    while True:
        try:
            command = task_queue.get()
            if command is None: break
            
            cmd_text = command.lower()
            response_message = ""
            handled_locally = False

            #FALLBACK 
            if cmd_text in ['exit', 'quit', 'goodbye', 'shutdown', 'stop']:
                voice.speak("MONDAY shutting down.", is_speaking_event)
                break
            elif "open youtube" in cmd_text:
                print("DEBUG: Caught locally -> YouTube")
                response_message = actions_module.search_youtube("")
                handled_locally = True
            elif "open notepad" in cmd_text:
                print("DEBUG: Caught locally -> Notepad")
                response_message = actions_module.open_notepad()
                handled_locally = True

            #LOCAL (Ollama)
            #LOCAL (Ollama)
            if not handled_locally:
                try:
                    intent_dict = brain.get_intent(command, history)
                    print(f"DEBUG: Clean Intent from Brain: {intent_dict}")
                    action_command = intent_dict.get('action', 'unknown')
                    search_query = (intent_dict.get('query') or intent_dict.get('search') or "")

                    # THE FULLY SYNCED SWITCHBOARD
                    if action_command == "search_youtube": response_message = actions_module.search_youtube(search_query)
                    elif action_command == "search_web": response_message = actions_module.search_web(search_query)
                    elif action_command == "chat": response_message = search_query 
                    elif action_command == "get_weather": response_message = actions_module.get_weather(search_query)
                    elif action_command == "get_top_headlines": response_message = actions_module.get_top_headlines(search_query)
                    elif action_command == "search_news_topic": response_message = actions_module.search_news_topic(search_query)
                    elif action_command == "amizone": response_message = actions_module.amizone()
                    elif action_command == "gemini": response_message = actions_module.gemini()
                    elif action_command == "lock_screen": response_message = actions_module.lock_screen()
                    elif action_command == "close_window": response_message = actions_module.close_window()
                    elif action_command == "open_notepad": response_message = actions_module.open_notepad(search_query)
                    elif action_command == "recall": response_message = actions_module.recall(search_query)
                    elif action_command == "remember":
                        if ":" in search_query:
                            k, v = search_query.split(":", 1)
                            response_message = actions_module.remember(k.strip(), v.strip())
                        else:
                            response_message = "I didn't catch exactly what you wanted me to remember."
                    else: response_message = "I'm not sure how to do that yet."
                    
                except Exception as e:
                    print(f"Brain Error: {e}")
                    response_message = "My local brain encountered an error."

            
            if response_message: 
                voice.speak(response_message, is_speaking_event)
                
                
                with task_queue.mutex:
                    task_queue.queue.clear()
            
            history.append(f"User: {command}")
            history.append(f"MONDAY: {response_message}")
            if len(history) > 10: history = history[-10:]
            
            task_queue.task_done()
            
            #UNLOCK.
            system_busy_event.clear()
            
        except Exception as e:
            print(f"Error in worker thread: {e}")
            system_busy_event.clear() # Failsafe unlock

def listener_thread(task_queue, is_speaking_event, system_busy_event):
    print("Listener thread started.")
    last_speech_time = 0 

    while True:
        
        if system_busy_event.is_set() or is_speaking_event.is_set():
            if is_speaking_event.is_set():
                last_speech_time = time.time()
            time.sleep(0.2) 
            continue
            
        command = voice.listen_for_command()
        
        if command:
            if time.time() - last_speech_time < 2.0:
                print(f"DEBUG: Ghost echo caught and destroyed.")
                continue

            
            system_busy_event.set()
            task_queue.put(command)
            
            if command.lower() in ['exit', 'quit', 'goodbye', 'shutdown']:
                task_queue.put(None)
                break

def main():
    task_queue = queue.Queue()
    history = []
    
    is_speaking_event = threading.Event() # Hardware Lock (Mouth)
    system_busy_event = threading.Event() # Logic Lock (Brain)
    
    try:
        brain.configure_brain()
        voice.speak("MONDAY systems are coming online.", is_speaking_event)
    except Exception as e:
        print(f"FATAL ERROR: {e}"); sys.exit(1)

    listener = threading.Thread(target=listener_thread, args=(task_queue, is_speaking_event, system_busy_event))
    worker = threading.Thread(target=worker_thread, args=(task_queue, history, is_speaking_event, system_busy_event))
    
    listener.daemon = worker.daemon = True
    listener.start(); worker.start()
    listener.join(); worker.join()
    print("MONDAY has shut down.")

if __name__ == "__main__":
    main()