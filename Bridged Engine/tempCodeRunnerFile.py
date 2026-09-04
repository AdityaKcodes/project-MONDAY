 # Thread 3: Remote Network Bridge Gateway (Listens for external devices)
    bridge = threading.Thread(
        target=bridge_server.run_bridge_thread, 
        args=(task_queue, is_speaking_event, system_busy_event)
    )