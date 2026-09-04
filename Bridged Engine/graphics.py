# main.py (Standalone Desktop App Build)
import action as actions_module
import brain, voice, sys, threading, queue, time
import customtkinter as ctk

# ==========================================
# 🎨 GUI SETUP (The Visual Hub)
# ==========================================
ctk.set_appearance_mode("dark")
ctk.set_default_color_theme("dark-blue")

class MondayApp(ctk.CTk):
    def __init__(self):
        super().__init__()
        self.title("MONDAY - Core System")
        self.geometry("850x650")
        self.configure(fg_color="#0a0a0a") # Deep dark background
        
        # Status Bar (Top)
        self.status_label = ctk.CTkLabel(self, text="INITIALIZING...", font=("Consolas", 18, "bold"), text_color="#555555")
        self.status_label.pack(pady=(20, 10))
        
        # Transcript Box (Center)
        self.textbox = ctk.CTkTextbox(self, width=800, height=550, font=("Consolas", 14), fg_color="#141414", text_color="#ffffff", state="disabled", wrap="word", corner_radius=10)
        self.textbox.pack(padx=20, pady=10)
        
        # Color Tags for Text
        self.textbox.tag_config("ADITYA", foreground="#00ffcc") # Neon Green
        self.textbox.tag_config("MONDAY", foreground="#00aaff") # Electric Blue
        self.textbox.tag_config("SYSTEM", foreground="#ff3333") # Warning Red

    def set_status(self, text, color):
        """Safely updates the top status bar from background threads."""
        self.status_label.configure(text=text, text_color=color)

    def write_log(self, sender, message):
        """Pushes new messages into the chat window."""
        self.textbox.configure(state="normal")
        self.textbox.insert("end", f"[{sender}]\n", sender) 
        self.textbox.insert("end", f"{message}\n\n")
        self.textbox.configure(state="disabled")
        self.textbox.see("end")

# Initialize the Window
app = MondayApp()

# ==========================================
# 🧠 THREAD LOGIC (The Background Engine)
# ==========================================
def worker_thread(task_queue, history, is_speaking_event, system_busy_event):
    app.after(0, app.set_status, "SYSTEM ONLINE - WAITING", "#00ff00")
    pending_action = None 

    while True:
        try:
            command = task_queue.get()
            if command is None: break
            
            cmd_text = command.lower()
            response_message = ""
            handled_locally = False

            app.after(0, app.set_status, "PROCESSING", "#ffcc00") # Yellow status

            # 🔄 CONTINUITY CHECK
            if pending_action == "youtube_search":
                response_message = actions_module.search_youtube(cmd_text)
                pending_action = None 
                handled_locally = True

            # 🛡️ THE LOCAL FALLBACK ENGINE
            if not handled_locally:
                if any(word in cmd_text for word in ['exit', 'quit', 'goodbye', 'shutdown', 'shut up']):
                    response_message = "MONDAY shutting down."
                    app.after(0, app.write_log, "MONDAY", response_message)
                    voice.speak(response_message, is_speaking_event)
                    app.after(1000, app.destroy) # Closes the GUI automatically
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

            # 🧠 THE LOCAL BRAIN (Ollama)
            if not handled_locally:
                try:
                    intent_dict = brain.get_intent(command, history)
                    action_command = intent_dict.get('action', 'unknown')
                    search_query = intent_dict.get('query', "")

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
                    else: response_message = "I'm not sure how to do that yet."
                    
                except Exception as e:
                    response_message = "My local brain encountered an error."

            # 🗣️ EXECUTION & CLEANUP
            if response_message: 
                app.after(0, app.write_log, "MONDAY", response_message)
                app.after(0, app.set_status, "SPEAKING", "#00bfff") # Cyan status
                voice.speak(response_message, is_speaking_event)
                
                with task_queue.mutex:
                    task_queue.queue.clear()
            
            history.append(f"User: {command}")
            history.append(f"MONDAY: {response_message}")
            if len(history) > 10: history = history[-10:]
            
            task_queue.task_done()
            system_busy_event.clear()
            app.after(0, app.set_status, "SYSTEM ONLINE - WAITING", "#00ff00")
            
        except Exception as e:
            system_busy_event.clear()

def listener_thread(task_queue, is_speaking_event, system_busy_event):
    last_speech_time = 0 
    while True:
        if system_busy_event.is_set() or is_speaking_event.is_set():
            if is_speaking_event.is_set():
                last_speech_time = time.time()
            time.sleep(0.2) 
            continue
            
        app.after(0, app.set_status, "LISTENING...", "#00ff00") # Green status
        command = voice.listen_for_command()
        
        if command:
            if time.time() - last_speech_time < 2.0:
                continue

            # Send your voice command to the GUI in Neon Green
            app.after(0, app.write_log, "ADITYA", command.capitalize())
            
            system_busy_event.set()
            task_queue.put(command)
            
            if any(word in command.lower() for word in ['exit', 'quit', 'goodbye', 'shutdown', 'shut up']):
                task_queue.put(None)
                break

# ==========================================
# 🚀 SYSTEM BOOT
# ==========================================
def boot_sequence():
    """Fires up the threads right after the GUI window loads."""
    task_queue = queue.Queue()
    history = []
    is_speaking_event = threading.Event()
    system_busy_event = threading.Event()
    
    try:
        brain.configure_brain()
    except Exception as e:
        app.write_log("SYSTEM", f"FATAL ERROR: {e}")
        return

    listener = threading.Thread(target=listener_thread, args=(task_queue, is_speaking_event, system_busy_event))
    worker = threading.Thread(target=worker_thread, args=(task_queue, history, is_speaking_event, system_busy_event))
    
    listener.daemon = worker.daemon = True
    listener.start(); worker.start()

    # Play the startup sound and log
    def initial_greeting():
        is_speaking_event.set()
        app.write_log("MONDAY", "MONDAY systems are coming online.")
        app.set_status("SPEAKING", "#00bfff")
        voice.speak("MONDAY systems are coming online.", is_speaking_event)
        is_speaking_event.clear()
        
    threading.Thread(target=initial_greeting, daemon=True).start()

if __name__ == "__main__":
    # Boot the AI threads 100 milliseconds after the GUI renders
    app.after(100, boot_sequence) 
    
    # This keeps the application window open and running
    app.mainloop()