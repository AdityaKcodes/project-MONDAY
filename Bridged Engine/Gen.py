import jwt

SHARED_SECRET_KEY = "MONDAY_SUPER_SECRET_KEY_CHANGE_ME"

payload = {
    "device_id": "phone_aditya_01",
    "friendly_name": "my phone",
    "tier": "tier1_permanent"
}

token = jwt.encode(payload, SHARED_SECRET_KEY, algorithm="HS256")
print("\n--- YOUR DEVICE TOKEN ---")
print(token)
print("-------------------------\n")