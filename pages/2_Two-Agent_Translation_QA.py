import json
import os
import streamlit as st
from ai_agents import run_two_agent_workflow

st.set_page_config(page_title="LinguaDesk — Two-Agent QA", page_icon="🤖", layout="wide")
st.title("🤖 Two-Agent Translation & QA")
st.caption("Local Ollama: Translator Agent → Reviewer–Editor Agent")

if "terms" not in st.session_state:
    st.session_state.terms = []
if "tm" not in st.session_state:
    st.session_state.tm = []
if "corpus" not in st.session_state:
    st.session_state.corpus = []
if "genre" not in st.session_state:
    st.session_state.genre = "General"

with st.sidebar:
    st.header("Local agent settings")
    ollama_url = st.text_input("Ollama API URL", value=os.getenv("OLLAMA_BASE_URL", "http://localhost:11434/v1"))
    model = st.text_input("Ollama model", value=os.getenv("OLLAMA_MODEL", "qwen2.5:14b"))
    target_language = st.text_input("Target language", value="Arabic")
    genre = st.text_input("Domain", value=st.session_state.genre)
    st.info("Local mode: text stays on this computer. No OPENAI_API_KEY is required.")

source = st.text_area("Source text", height=240, placeholder="Enter the source segment to translate…")
run = st.button("Run two-agent workflow", type="primary", disabled=not source.strip())

if run:
    glossary = st.session_state.get("terms", [])
    tm_context = "\n".join(f"{x.get('source','')} → {x.get('target','')}" for x in st.session_state.get("tm", [])[:8])
    corpus_context = "\n".join(x.get("text", "")[:500] for x in st.session_state.get("corpus", [])[:5])
    try:
        with st.spinner("Translator Agent is drafting, then Reviewer–Editor Agent is checking…"):
            result = run_two_agent_workflow(source, target_language, genre, glossary, tm_context, corpus_context, ollama_url, model)
        st.session_state.two_agent_result = result
    except Exception as exc:
        st.error(f"Local Ollama workflow failed: {exc}")

result = st.session_state.get("two_agent_result")
if result:
    review = result["review"]
    left, right = st.columns(2)
    with left:
        st.subheader("Translator Agent — Draft")
        st.text_area("Draft translation", result["draft"], height=260)
    with right:
        st.subheader("Reviewer–Editor Agent — Final")
        st.text_area("Final translation", result["final_translation"], height=260)
    st.divider()
    c1, c2, c3 = st.columns(3)
    c1.metric("Accuracy score", f"{review['accuracy_score']}/10")
    with c2:
        st.subheader("Issues found")
        st.json(review["issues_found"])
    with c3:
        st.subheader("Suggested fixes")
        st.json(review["suggested_fixes"])
    st.download_button("Download agent report", json.dumps(result, ensure_ascii=False, indent=2).encode("utf-8"), "linguadesk_two_agent_report.json", "application/json")
