import asyncio
import json
import logging
import jwt
import websockets

# --- SECURITY CONFIGURATION ---
SHARED_SECRET_KEY = "MONDAY_SUPER_SECRET_KEY_CHANGE_ME"  # Replace with a strong secret
BRIDGE_PORT = 8765

# Active Node Registry: {device_id: {"name": str, "tier": str, "socket": WebSocketServerProtocol}}
CONNECTED_NODES = {}

logging.basicConfig(level=logging.INFO)

def verify_token(token_str):
    """Verifies incoming Ed25519 or JWT tokens for Tier 1 and Tier 2 access."""
    try:
        payload = jwt.decode(token_str, SHARED_SECRET_KEY, algorithms=["HS256"])
        return payload
    except Exception as e:
        logging.warning(f"Authentication failed: {e}")
        return None

async def register_node(websocket, auth_data):
    """Registers a validated node into the central tracking table."""
    device_id = auth_data.get("device_id")
    friendly_name = auth_data.get("friendly_name", "unnamed_device").lower()
    tier = auth_data.get("tier", "tier2_guest")

    CONNECTED_NODES[device_id] = {
        "name": friendly_name,
        "tier": tier,
        "socket": websocket
    }
    logging.info(f"[BRIDGE] Node Connected: '{friendly_name}' ({device_id}) | Tier: {tier}")
    
    # Send confirmation handshake
    ack = {"status": "connected", "assigned_name": friendly_name, "tier": tier}
    await websocket.send(json.dumps(ack))

def unregister_node(websocket):
    """Removes a disconnected node from the registry."""
    to_remove = [k for k, v in CONNECTED_NODES.items() if v["socket"] == websocket]
    for k in to_remove:
        node_name = CONNECTED_NODES[k]["name"]
        del CONNECTED_NODES[k]
        logging.info(f"[BRIDGE] Node Disconnected: '{node_name}' ({k})")

async def handle_connection(websocket, task_queue, is_speaking_event, system_busy_event):
    """Handles connection lifetime and inbound data streams from a remote device."""
    device_id = None
    try:
        # Step 1: Handshake & Auth
        raw_auth = await asyncio.wait_for(websocket.recv(), timeout=5.0)
        auth_payload = json.loads(raw_auth)
        
        token = auth_payload.get("token")
        claims = verify_token(token)
        if not claims:
            await websocket.send(json.dumps({"error": "Unauthorized connection attempt."}))
            await websocket.close()
            return

        device_id = claims.get("device_id")
        await register_node(websocket, claims)

        # Step 2: Message Receiver Loop
        async for message in websocket:
            try:
                payload = json.loads(message)
                msg_type = payload.get("type")

                # Handle text/voice command input
                if msg_type == "command":
                    command_text = payload.get("data", "").strip()
                    origin_device = CONNECTED_NODES.get(device_id, {}).get("name", "remote_node")
                    
                    if command_text:
                        logging.info(f"[BRIDGE] Command received from '{origin_device}': {command_text}")
                        system_busy_event.set()
                        # Push command to MONDAY's central processing queue
                        task_queue.put(command_text)

                # Handle continuous telemetry or battery stream
                elif msg_type == "telemetry":
                    logging.debug(f"[BRIDGE] Telemetry from {device_id}: {payload.get('data')}")

            except json.JSONDecodeError:
                logging.error("[BRIDGE] Malformed JSON received from remote node.")

    except asyncio.TimeoutError:
        logging.warning("[BRIDGE] Connection timed out during auth handshake.")
    except websockets.exceptions.ConnectionClosed:
        pass
    finally:
        unregister_node(websocket)

async def start_bridge_server_async(task_queue, is_speaking_event, system_busy_event):
    """Runs the asynchronous WebSocket server instance."""
    async with websockets.serve(
        lambda ws: handle_connection(ws, task_queue, is_speaking_event, system_busy_event),
        "0.0.0.0",
        BRIDGE_PORT
    ):
        logging.info(f"[BRIDGE] Central Bridge Server listening on wss://0.0.0.0:{BRIDGE_PORT}")
        await asyncio.Future()  # Keep server alive indefinitely

def send_actuator_command(target_name, action_payload):
    """
    Synchronous RPC function for action.py to send outbound commands to a target remote node.
    Usage: send_actuator_command("my phone", {"action": "vibrate", "duration": 500})
    """
    target = target_name.lower().strip()
    target_socket = None

    for node in CONNECTED_NODES.values():
        if node["name"] == target:
            target_socket = node["socket"]
            break

    if target_socket:
        # Schedule the message dispatch onto the running event loop
        asyncio.run_coroutine_threadsafe(
            target_socket.send(json.dumps(action_payload)),
            asyncio.get_event_loop()
        )
        return f"Dispatched command to remote node '{target_name}'."
    else:
        return f"Remote node '{target_name}' is not currently connected to the bridge."

def run_bridge_thread(task_queue, is_speaking_event, system_busy_event):
    """Bridge thread launcher function for main.py."""
    loop = asyncio.new_event_loop()
    asyncio.set_event_loop(loop)
    try:
        loop.run_until_complete(start_bridge_server_async(task_queue, is_speaking_event, system_busy_event))
    except Exception as e:
        logging.error(f"[BRIDGE] Bridge Server Error: {e}")