# app/ui.py
import streamlit as st
import requests
import base64
import os

# -------------------------
# Config
# -------------------------
try:
    API_BASE = st.secrets.get("API_BASE", os.getenv("API_BASE", "http://127.0.0.1:8000"))
except Exception:
    API_BASE = os.getenv("API_BASE", "http://127.0.0.1:8000")

CHAT_ENDPOINT = f"{API_BASE}/chat"
INGEST_ENDPOINT = f"{API_BASE}/ingest"

DEMO_USERS = {
    "Tony (Engineering)": ("Tony", "password123"),
    "Bruce (Marketing)": ("Bruce", "securepass"),
    "Sam (Finance)": ("Sam", "financepass"),
    "Peter (Engineering)": ("Peter", "pete123"),
    "Natasha (HR)": ("Natasha", "hrpass123"),
    "Admin (C-Level / Ingest)": ("Admin", "adminpw")
}

def encode_basic_auth(username: str, password: str) -> str:
    token = f"{username}:{password}"
    return base64.b64encode(token.encode()).decode()

def call_chat(username: str, password: str, message: str, top_k: int=5, max_new_tokens: int=300, temperature: float=0.2, timeout: int=60):
    headers = {"Authorization": f"Basic {encode_basic_auth(username, password)}", "Content-Type": "application/json"}
    payload = {"message": message, "top_k": top_k, "max_new_tokens": max_new_tokens, "temperature": temperature}
    resp = requests.post(CHAT_ENDPOINT, json=payload, headers=headers, timeout=timeout)
    resp.raise_for_status()
    return resp.json()

def call_ingest(username: str, password: str):
    headers = {"Authorization": f"Basic {encode_basic_auth(username, password)}"}
    resp = requests.post(INGEST_ENDPOINT, headers=headers, timeout=300)
    resp.raise_for_status()
    return resp.json()

# -------------------------
# Page Config & Styling
# -------------------------
st.set_page_config(page_title="FINSOLVE-RAG — Enterprise RBAC Copilot", page_icon="🛡️", layout="wide")

st.markdown("""
<style>
    .main-header {
        font-size: 2rem;
        font-weight: 700;
        background: linear-gradient(90deg, #2563eb, #7c3aed);
        -webkit-background-clip: text;
        -webkit-text-fill-color: transparent;
        margin-bottom: 0.2rem;
    }
</style>
""", unsafe_allow_html=True)

# -------------------------
# Session State
# -------------------------
if "username" not in st.session_state:
    st.session_state.username = "Sam"
if "password" not in st.session_state:
    st.session_state.password = "financepass"
if "history" not in st.session_state:
    st.session_state.history = []

# -------------------------
# Sidebar
# -------------------------
with st.sidebar:
    st.title("🔐 Login & Role Settings")
    
    selected_demo = st.selectbox("Quick Demo Login", list(DEMO_USERS.keys()))
    if st.button("Apply Quick Login", use_container_width=True):
        u, p = DEMO_USERS[selected_demo]
        st.session_state.username = u
        st.session_state.password = p
        st.success(f"Logged in as {u}")
        st.rerun()

    st.markdown("---")
    st.subheader("Manual Credentials")
    st.session_state.username = st.text_input("Username", value=st.session_state.username)
    st.session_state.password = st.text_input("Password", value=st.session_state.password, type="password")

    st.markdown("---")
    st.subheader("⚡ Data Ingestion")
    if st.button("Run Ingest Dataset", use_container_width=True):
        with st.spinner("Indexing dataset into ChromaDB..."):
            try:
                res = call_ingest(st.session_state.username, st.session_state.password)
                st.success(f"Successfully indexed {res.get('chunks_indexed', 0)} document chunks!")
            except Exception as e:
                st.error(f"Ingestion failed: {e}")

    if st.button("Clear Chat History", use_container_width=True):
        st.session_state.history = []
        st.rerun()

# -------------------------
# Header & Settings
# -------------------------
st.markdown('<div class="main-header">🛡️ FINSOLVE-RAG — Enterprise RBAC Copilot</div>', unsafe_allow_html=True)
st.caption(f"Logged in as **{st.session_state.username}** | Powered by Groq AI & Role-Filtered ChromaDB RAG")


with st.expander("⚙️ Advanced RAG Parameters", expanded=False):
    c1, c2, c3 = st.columns(3)
    with c1:
        top_k = st.slider("Top K Chunks", 1, 10, 5)
    with c2:
        temperature = st.slider("LLM Temperature", 0.0, 1.0, 0.2, step=0.05)
    with c3:
        max_new_tokens = st.slider("Max New Tokens", 100, 1000, 300, step=50)

# -------------------------
# Render Chat History
# -------------------------
for msg in st.session_state.history:
    with st.chat_message(msg["role"]):
        st.markdown(msg["content"])
        if msg.get("sources"):
            with st.expander(f"📚 {len(msg['sources'])} Cited Source Document(s)"):
                for s in msg["sources"]:
                    st.write(f"- `{s}`")

# -------------------------
# User Chat Input
# -------------------------
user_query = st.chat_input("Ask a question about financial reports, HR policies, marketing, or engineering docs...")

if user_query:
    if not st.session_state.username or not st.session_state.password:
        st.error("Please provide valid username and password in the sidebar.")
    else:
        # Display user message immediately
        st.session_state.history.append({"role": "user", "content": user_query})
        with st.chat_message("user"):
            st.markdown(user_query)

        # Generate bot response
        with st.chat_message("assistant"):
            with st.spinner("Searching RBAC vector database & generating answer via Groq..."):
                try:
                    res = call_chat(
                        st.session_state.username,
                        st.session_state.password,
                        user_query,
                        top_k=top_k,
                        max_new_tokens=max_new_tokens,
                        temperature=temperature
                    )
                    answer = res.get("answer", "No response received.")
                    sources = res.get("sources", [])

                    st.markdown(answer)
                    if sources:
                        with st.expander(f"📚 {len(sources)} Cited Source Document(s)"):
                            for s in sources:
                                st.write(f"- `{s}`")

                    st.session_state.history.append({
                        "role": "assistant",
                        "content": answer,
                        "sources": sources
                    })
                except Exception as e:
                    err_msg = f"❌ **Error querying backend:** {e}"
                    st.error(err_msg)
                    st.session_state.history.append({"role": "assistant", "content": err_msg})


