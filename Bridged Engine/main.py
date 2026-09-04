import action as actions_module
from rich.console import Console
from rich.panel import Panel

import brain, voice, sys, threading, queue, time
import bridge_server  # Central Bridge Module
console = Console()

# Unified list of exit triggers
EXIT_WORDS = ['exit', 'quit', 'goodbye', 'shutdown', 'shut up']

def worker_thread(task_queue, history, is_speaking_event, system_busy_event):
    print("Worker thread started.")
    pending_action = None 

    while True:
        try:
            command = task_queue.get()
            if command is None:
                task_queue.task_done()
                break
            
            cmd_text = command.lower()
            response_message = ""
            handled_locally = False

            # ==========================================
            # CONTINUITY
            # ==========================================
            if pending_action == "youtube_search":
                response_message = actions_module.search_youtube(cmd_text)
                pending_action = None 
                handled_locally = True

            # ==========================================
            # FALLBACK
            # ==========================================
            if not handled_locally:
                if any(word in cmd_text for word in EXIT_WORDS):
                    voice.speak("MONDAY shutting down.", is_speaking_event)
                    task_queue.task_done()
                    system_busy_event.clear()
                    break
                elif "open youtube" in cmd_text:
                    response_message = "What would you like to search for on YouTube?"
                    pending_action = "youtube_search"
                    handled_locally = True
                elif "open notepad" in cmd_text:
                    response_message = actions_module.open_notepad()
                    handled_locally = True
                elif "help" in cmd_text or "what can you do" in cmd_text:
                    response_message = actions_module.get_help()
                    handled_locally = True

            # ==========================================
            # LOCAL BRAIN (Ollama)
            # ==========================================
            if not handled_locally:
                try:
                    intent_dict = brain.get_intent(command, history)
                    action_command = intent_dict.get('action', 'unknown')
                    
                    # Robust Payload Extraction (Check 'query', fallback to 'key')
                    search_query = intent_dict.get('query') or intent_dict.get('key') or ""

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
                    elif action_command == "system_diagnostic": response_message = actions_module.system_diagnostic()
                    elif action_command == "help": response_message = actions_module.get_help()
                    elif action_command == "remember":
                        if ":" in search_query:
                            k, v = search_query.split(":", 1)
                            response_message = actions_module.remember(k.strip(), v.strip())
                        elif " is " in search_query:
                            k, v = search_query.split(" is ", 1)
                            response_message = actions_module.remember(k.strip(), v.strip())
                        else:
                            note_key = f"note_{int(time.time() % 1000)}"
                            response_message = actions_module.remember(note_key, search_query)
                    
                except Exception as e:
                    print(f"Brain Error: {e}")
                    response_message = "My local brain encountered an error."

            # ==========================================
            # EXECUTION & CLEANUP
            # ==========================================
            if response_message: 
                console.print(Panel(f"[bold cyan]{response_message}[/bold cyan]", title="[bold blue]MONDAY[/bold blue]", border_style="blue"))
                voice.speak(response_message, is_speaking_event)

            history.append(f"User: {command}")
            history.append(f"MONDAY: {response_message}")
            if len(history) > 10: 
                history = history[-10:]
            
        except Exception as e:
            print(f"Error in worker thread: {e}")
        finally:
            task_queue.task_done()
            system_busy_event.clear()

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
                continue

            console.print(Panel(f"[bold green]{command.capitalize()}[/bold green]", title="[bold white]ADITYA[/bold white]", border_style="green", style="dim"))

            system_busy_event.set()
            task_queue.put(command)
            
            # Matched fuzzy check with worker
            if any(word in command.lower() for word in EXIT_WORDS):
                task_queue.put(None)
                break

def main():
    task_queue = queue.Queue()
    history = []
    
    is_speaking_event = threading.Event()
    system_busy_event = threading.Event()
    
    try:
        brain.configure_brain()
        voice.speak("MONDAY systems are coming online.", is_speaking_event)
    except Exception as e:
        print(f"FATAL ERROR: {e}")
        sys.exit(1)

    listener = threading.Thread(target=listener_thread, args=(task_queue, is_speaking_event, system_busy_event))
    worker = threading.Thread(target=worker_thread, args=(task_queue, history, is_speaking_event, system_busy_event))
    bridge = threading.Thread(
            target=bridge_server.run_bridge_thread, 
            args=(task_queue, is_speaking_event, system_busy_event)
        )
    # Thread 3: Remote Network Bridge Gateway (Listens for external devices)
    # bridge = threading.Thread(
    #     target=bridge_server.run_bridge_thread, 
    #     args=(task_queue, is_speaking_event, system_busy_event)
    # )
    
    listener.daemon = worker.daemon = True
    listener.start()
    worker.start()
    
    listener.join()
    worker.join()
    print("MONDAY has shut down.")

if __name__ == "__main__":
    main()