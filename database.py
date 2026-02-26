import sqlite3
import datetime
import os

DB_PATH = os.environ.get("DB_PATH", "usage.db")

def get_connection():
    return sqlite3.connect(DB_PATH)

def init_db():
    conn = get_connection()
    cursor = conn.cursor()
    
    # API Usage Table
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS api_usage (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            timestamp DATETIME DEFAULT CURRENT_TIMESTAMP,
            provider TEXT NOT NULL,
            model TEXT NOT NULL,
            tokens_prompt INTEGER DEFAULT 0,
            tokens_completion INTEGER DEFAULT 0,
            cost REAL DEFAULT 0.0,
            agent_name TEXT,
            task TEXT
        )
    """)
    
    # Agent Health Table
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS agent_health (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            timestamp DATETIME DEFAULT CURRENT_TIMESTAMP,
            agent_name TEXT NOT NULL,
            status TEXT NOT NULL,
            response_time_ms INTEGER
        )
    """)
    
    # Alerts Log Table
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS alerts_log (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            timestamp DATETIME DEFAULT CURRENT_TIMESTAMP,
            level TEXT NOT NULL,
            message TEXT NOT NULL
        )
    """)
    
    conn.commit()
    conn.close()

def log_usage(provider: str, model: str, tokens_prompt: int, tokens_completion: int, cost: float, agent_name: str = "", task: str = ""):
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute(
        "INSERT INTO api_usage (provider, model, tokens_prompt, tokens_completion, cost, agent_name, task) VALUES (?, ?, ?, ?, ?, ?, ?)",
        (provider, model, tokens_prompt, tokens_completion, cost, agent_name, task)
    )
    conn.commit()
    conn.close()

def log_health(agent_name: str, status: str, response_time_ms: int = 0):
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute(
        "INSERT INTO agent_health (agent_name, status, response_time_ms) VALUES (?, ?, ?)",
        (agent_name, status, response_time_ms)
    )
    conn.commit()
    conn.close()

def log_alert(level: str, message: str):
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute(
        "INSERT INTO alerts_log (level, message) VALUES (?, ?)",
        (level, message)
    )
    conn.commit()
    conn.close()

if __name__ == "__main__":
    init_db()
    print(f"Database initialized at {DB_PATH}")
