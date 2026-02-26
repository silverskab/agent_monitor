import os
import time
import requests
from dotenv import load_dotenv
from database import init_db, log_usage, log_health, log_alert

# Load env variables
load_dotenv()

# Configuration
TELEGRAM_BOT_TOKEN = os.environ.get("TELEGRAM_BOT_TOKEN")
TELEGRAM_CHAT_ID = os.environ.get("TELEGRAM_CHAT_ID")
POLL_INTERVAL = int(os.environ.get("POLL_INTERVAL", 300)) # Default 5 mins

# Dummy check functions - need actual API implementation based on docs
def check_anthropic_usage():
    # In a real app, Anthropic doesn't have a direct /usage endpoint
    # You would typically calculate this locally or parse billing emails
    # For now, returning mock data
    return {"cost": 0.0, "limit": float(os.environ.get("ANTHROPIC_LIMIT", 50.0))}

def check_openrouter_usage():
    headers = {"Authorization": f"Bearer {os.environ.get('OPENROUTER_API_KEY')}"}
    try:
        response = requests.get("https://openrouter.ai/api/v1/auth/key", headers=headers, timeout=10)
        if response.status_code == 200:
            data = response.json().get("data", {})
            return {"cost": data.get("usage", 0.0), "limit": data.get("limit", float(os.environ.get("OPENROUTER_LIMIT", 100.0)))}
    except Exception as e:
        print(f"Error checking OpenRouter: {e}")
    return {"cost": 0.0, "limit": 100.0}

def check_openai_usage():
    # OpenAI usage API is complex to query programmatically for $ amounts now
    # Returning mock data for the example
    return {"cost": 0.0, "limit": float(os.environ.get("OPENAI_LIMIT", 50.0))}

def check_agent_health(name, url):
    start = time.time()
    status = "down"
    try:
        res = requests.get(url, timeout=5)
        if res.status_code == 200:
            status = "up"
    except Exception:
        pass
    
    elapsed_ms = int((time.time() - start) * 1000)
    log_health(name, status, elapsed_ms)
    return status

def send_telegram_alert(message):
    if not TELEGRAM_BOT_TOKEN or not TELEGRAM_CHAT_ID:
        return
    url = f"https://api.telegram.org/bot{TELEGRAM_BOT_TOKEN}/sendMessage"
    payload = {"chat_id": TELEGRAM_CHAT_ID, "text": message}
    try:
        requests.post(url, json=payload, timeout=10)
        log_alert("INFO", f"Telegram alert sent: {message}")
    except Exception as e:
        log_alert("ERROR", f"Failed to send Telegram alert: {e}")

def run_monitor():
    init_db()
    print("Starting agent monitor...")
    
    while True:
        try:
            # 1. Health Checks
            a0_status = check_agent_health("Agent0", os.environ.get("AGENT_ZERO_URL", "http://localhost:50001"))
            claw_status = check_agent_health("OpenClaw", os.environ.get("OPENCLAW_URL", "http://localhost:3000"))
            
            if a0_status == "down":
                send_telegram_alert("⚠️ Alert: Agent0 is DOWN!")
            if claw_status == "down":
                send_telegram_alert("⚠️ Alert: OpenClaw is DOWN!")
                
            # 2. Usage Checks
            # Note: Because Anthropic/OpenAI don't expose live $ cost easily via API,
            #       a real-world implementation relies on OpenRouter's limits or tracking local token counts.
            
            providers = [
                ("OpenRouter", check_openrouter_usage()),
                # ("Anthropic", check_anthropic_usage()), 
                # ("OpenAI", check_openai_usage())
            ]
            
            for provider_name, usage_data in providers:
                cost = usage_data.get("cost", 0)
                limit = usage_data.get("limit", 100)
                
                # Mock logging it
                log_usage(provider_name, "misc", 0, 0, cost, "System", "Polling")
                
                if limit and limit > 0:
                    percent_used = (cost / limit) * 100
                    if percent_used >= 90:
                        send_telegram_alert(f"🚨 CRITICAL: {provider_name} usage is at {percent_used:.1f}% (${cost} / ${limit})")
                    elif percent_used >= 80:
                        send_telegram_alert(f"⚠️ Warning: {provider_name} usage is at {percent_used:.1f}% (${cost} / ${limit})")

            print(f"Polling completed. Sleeping for {POLL_INTERVAL} seconds.")
        except Exception as e:
            print(f"Monitor loop error: {e}")
            log_alert("ERROR", f"Monitor loop exception: {e}")
            
        time.sleep(POLL_INTERVAL)

if __name__ == "__main__":
    run_monitor()
