import json
import os
import subprocess

AGENT_ZERO_SETTINGS_PATH = os.environ.get("AGENT_ZERO_SETTINGS_PATH", "/root/agent-zero-data/settings.json")

def get_agent_zero_config():
    """Reads Agent Zero's current API and model configuration."""
    try:
        # Since the app runs as 'konstantin' and AgentZero files might be owned by 'root'
        # We may need sudo to read it if permissions restrict it. Assuming read access for now.
        with open(AGENT_ZERO_SETTINGS_PATH, 'r') as f:
            data = json.load(f)
            return {
                "chat_provider": data.get("chat_model_provider", ""),
                "chat_model": data.get("chat_model_name", ""),
                "browser_provider": data.get("browser_model_provider", ""),
                "browser_model": data.get("browser_model_name", ""),
                "util_provider": data.get("util_model_provider", ""),
                "util_model": data.get("util_model_name", "")
            }
    except Exception as e:
        return {"error": str(e)}

def apply_agent_zero_config(new_config: dict):
    """Writes new configuration to Agent Zero and restarts the Docker container."""
    try:
        # 1. Read existing
        with open(AGENT_ZERO_SETTINGS_PATH, 'r') as f:
            data = json.load(f)
        
        # 2. Update specific fields
        if 'chat_provider' in new_config: data['chat_model_provider'] = new_config['chat_provider']
        if 'chat_model' in new_config: data['chat_model_name'] = new_config['chat_model']
        
        if 'browser_provider' in new_config: data['browser_model_provider'] = new_config['browser_provider']
        if 'browser_model' in new_config: data['browser_model_name'] = new_config['browser_model']
        
        if 'util_provider' in new_config: data['util_model_provider'] = new_config['util_provider']
        if 'util_model' in new_config: data['util_model_name'] = new_config['util_model']
        
        # 3. Write back (Requires write permissions or sudo)
        with open(AGENT_ZERO_SETTINGS_PATH, 'w') as f:
            json.dump(data, f, indent=4)
        
        # 4. Restart container
        subprocess.run(["sudo", "docker", "restart", "agent-zero"], check=True, capture_output=True)
        return {"success": True, "message": "Agent Zero configuration updated and restarted successfully."}
    except subprocess.CalledProcessError as e:
        return {"success": False, "message": f"Config saved but failed to restart Docker: {e.stderr}"}
    except Exception as e:
        return {"success": False, "message": f"Failed to modify config: {e}"}

# Note: OpenClaw configuration parser goes here when its config file path is confirmed
# Typically it's in a .env or a similar JSON file in the OpenClaw directory
