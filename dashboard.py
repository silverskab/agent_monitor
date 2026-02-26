import streamlit as st
import pandas as pd
import plotly.express as px
import sqlite3
import os

DB_PATH = os.environ.get("DB_PATH", "usage.db")

def get_db_connection():
    try:
        conn = sqlite3.connect(DB_PATH)
        return conn
    except Exception as e:
        st.error(f"Failed to connect to Database at {DB_PATH}: {e}")
        return None

# Page Configuration
st.set_page_config(page_title="Agent Monitor", page_icon="🤖", layout="wide")

st.title("🤖 Agent & API Usage Monitor")
st.markdown("Monitor API spending, rate limits, and the health status of local Agent0 and OpenClaw instances.")

conn = get_db_connection()

if conn is None:
    st.stop()

# Auto Refresh 
st.sidebar.markdown(f"**Database**: `{DB_PATH}`")
if st.sidebar.button("🔄 Refresh Data"):
    st.rerun()

# --- Section 1: Agent Health Status ---
st.header("1. Local Agent Health")

try:
    health_query = """
        SELECT agent_name, status, MAX(timestamp) as last_checked 
        FROM agent_health 
        GROUP BY agent_name
    """
    df_health = pd.read_sql_query(health_query, conn)
    
    if not df_health.empty:
        col1, col2 = st.columns(2)
        for index, row in df_health.iterrows():
            with col1 if index % 2 == 0 else col2:
                status_color = "🟢 UP" if row['status'] == 'up' else "🔴 DOWN"
                st.metric(label=f"Status: {row['agent_name']}", value=status_color, delta=f"Last checked: {row['last_checked']}")
    else:
        st.info("No health data recorded yet.")
except Exception as e:
    st.warning(f"Could not load health data. Ensure monitoring script is running. Error: {e}")

st.divider()

# --- Section 2: API Usage & Costs ---
st.header("2. API Usage & Spend")

try:
    usage_query = """
        SELECT timestamp, provider, model, agent_name, task, cost 
        FROM api_usage 
        ORDER BY timestamp DESC
    """
    df_usage = pd.read_sql_query(usage_query, conn)
    
    if not df_usage.empty:
        df_usage['timestamp'] = pd.to_datetime(df_usage['timestamp'])
        
        # Top KPI Metrics
        total_spend = df_usage['cost'].sum()
        col1, col2, col3 = st.columns(3)
        col1.metric("Total API Spend Recorded", f"${total_spend:.4f}")
        
        provider_spends = df_usage.groupby('provider')['cost'].sum().reset_index()
        for idx, row in provider_spends.iterrows():
             st.sidebar.metric(f"Spend: {row['provider']}", f"${row['cost']:.4f}")

        # Usage Chart over time
        st.subheader("Accumulated Cost Over Time")
        df_usage.sort_values(by="timestamp", inplace=True)
        df_usage['cumulative_cost'] = df_usage.groupby('provider')['cost'].cumsum()
        
        fig = px.line(df_usage, x="timestamp", y="cumulative_cost", color="provider", markers=True)
        st.plotly_chart(fig, use_container_width=True)

        # Raw Data Table
        st.subheader("Recent API Calls Log")
        st.dataframe(df_usage.sort_values(by="timestamp", ascending=False).head(50), use_container_width=True)
    else:
        st.info("No API usage data recorded yet. Wait for the monitor to poll the providers.")
except Exception as e:
    st.warning(f"Could not load usage data. Error: {e}")

st.divider()

# --- Section 3: Recent Alerts log ---
st.header("3. Alerts Log (Telegram Notifications)")

try:
    alerts_query = "SELECT timestamp, level, message FROM alerts_log ORDER BY timestamp DESC LIMIT 20"
    df_alerts = pd.read_sql_query(alerts_query, conn)
    
    if not df_alerts.empty:
        st.dataframe(df_alerts, use_container_width=True)
    else:
        st.info("No recent alerts triggered.")
except Exception as e:
    st.warning(f"Could not load alerts data. Error: {e}")

conn.close()
# --- Section 4: Model Control Center (Dynamic Switching) ---
st.header("4. Model Control Center")
st.markdown("Switch Agent models manually to bypass API limits, or create an OpenRouter fallback chain (e.g. `anthropic/claude-3.5-sonnet,google/gemini-1.5-pro`)")

try:
    import configurator
    a0_config = configurator.get_agent_zero_config()
    
    if "error" in a0_config:
        st.warning(f"Could not read Agent Zero config: {a0_config['error']}")
    else:
        with st.expander("🛠️ Configure Agent Zero Models", expanded=True):
            with st.form("agent_zero_model_switch"):
                st.subheader("Current Assignments")
                col1, col2 = st.columns(2)
                
                # Chat provider/model
                c_prov = col1.selectbox("Chat Provider", ["openrouter", "anthropic", "openai", "google", "ollama"], index=["openrouter", "anthropic", "openai", "google", "ollama"].index(a0_config.get("chat_provider", "openrouter")))
                c_mod = col1.text_input("Chat Model(s)", value=a0_config.get("chat_model", ""), help="Use comma separation for OpenRouter fallbacks (e.g. claude,gemini)")
                
                # Utils provider/model
                u_prov = col2.selectbox("Util Provider", ["openrouter", "anthropic", "openai", "google", "ollama"], index=["openrouter", "anthropic", "openai", "google", "ollama"].index(a0_config.get("util_provider", "openrouter")))
                u_mod = col2.text_input("Util Model(s)", value=a0_config.get("util_model", ""))
                
                # Preset Quick Actions
                st.markdown("**Quick Swaps:**")
                if st.form_submit_button("Switch to Gemini (Google Native)"):
                    res = configurator.apply_agent_zero_config({
                        "chat_provider": "google", "chat_model": "gemini-1.5-pro",
                        "util_provider": "google", "util_model": "gemini-1.5-flash"
                    })
                    if res["success"]: st.success(res["message"])
                    else: st.error(res["message"])

                if st.form_submit_button("Setup OpenRouter Fallback Router (Claude -> Gemini)"):
                    res = configurator.apply_agent_zero_config({
                        "chat_provider": "openrouter", "chat_model": "anthropic/claude-3.5-sonnet:beta,google/gemini-1.5-pro",
                        "util_provider": "openrouter", "util_model": "anthropic/claude-3-5-haiku-20241022:beta,google/gemini-1.5-flash"
                    })
                    if res["success"]: st.success(res["message"])
                    else: st.error(res["message"])

                st.divider()
                submitted = st.form_submit_button("Apply Custom Fields & Restart Agent Zero", type="primary")
                if submitted:
                    res = configurator.apply_agent_zero_config({
                        "chat_provider": c_prov, "chat_model": c_mod,
                        "util_provider": u_prov, "util_model": u_mod
                    })
                    if res.get("success"):
                        st.success(res["message"])
                    else:
                        st.error(res.get("message", "Unknown error modifying config."))
                        
except ImportError:
    st.info("Configurator module not found. Model switching disabled.")
except Exception as e:
    st.error(f"Error rendering Model Control Center: {e}")
