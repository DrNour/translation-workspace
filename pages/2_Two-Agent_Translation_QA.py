import json
import os

import streamlit as st

from ai_agents import run_two_agent_workflow


st.set_page_config(page_title="LinguaDesk — Two-Agent QA", page_icon="🤖", layout="wide")
st.title("🤖 Two-Agent Translation & QA")
st.caption("Translator Agent → Reviewer–Editor Agent")

if "terms" not in st.session_state:
    st.session_state.terms = []
if "tm" not in st.session_state:
    st.session_state.tm = []
if "corpus" not in st.session_state:
    st.session_state.corpus = []
if "genre" not in st.session_state:
    st.session_state.genre = "General"
if "language_pair" not in st.session_state:
    st.session_state.language_pair = "English → Arabic"

with st.sidebar:
    st.header("Agent settings")
    model = st.text_input("AI model", value="gpt-4.1-mini")
    target_language = st.text_input(
        "Target language",
        value=st.session_state.language_pair.split(" → ")[-1],
    )
    genre = st.text_input("Domain", value=st.session_state.genre)
    st.caption("The workflow uses LinguaDesk's configured OPENAI_API_KEY.")

source = st.text_area(
    "Source text",
    height=240,
    placeholder="Enter the source segment to translate…",
)

run = st.button("Run two-agent workflow", type="primary", disabled=not source.strip())

if run:
    api_key = None
    try:
        api_key = st.secrets.get("OPENAI_API_KEY") or os.getenv("OPENAI_API_KEY")
    except Exception:
        api_key = os.getenv("OPENAI_API_KEY")

    if not api_key:
        st.error("Add OPENAI_API_KEY to Streamlit secrets before running the agents.")
        st.stop()

    glossary = st.session_state.get("terms", [])
    tm_context = "\n".join(
        f"{item.get('source', '')} → {item.get('target', '')}"
        for item in st.session_state.get("tm", [])[:8]
    )
    corpus_context = "\n".join(
        item.get("text", "")[:500]
        for item in st.session_state.get("corpus", [])[:5]
    )

    try:
        with st.spinner("Translator Agent is drafting, then Reviewer–Editor Agent is checking…"):
            result = run_two_agent_workflow(
                source=source,
                target_language=target_language,
                genre=genre,
                glossary=glossary,
                tm_context=tm_context,
                corpus_context=corpus_context,
                api_key=api_key,
                model=model,
            )
        st.session_state.two_agent_result = result
    except Exception as exc:
        st.error(f"Workflow failed: {exc}")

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

    st.download_button(
        "Download agent report",
        json.dumps(result, ensure_ascii=False, indent=2).encode("utf-8"),
        "linguadesk_two_agent_report.json",
        "application/json",
    )
