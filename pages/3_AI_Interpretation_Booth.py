import os
import tempfile

import streamlit as st
from faster_whisper import WhisperModel
from openai import OpenAI


st.set_page_config(page_title="LinguaDesk — AI Interpretation Booth", page_icon="🎙️", layout="centered")
st.title("🎙️ AI Interpretation Booth")
st.caption("Local Faster-Whisper transcription → local Ollama interpretation")

if "context_history" not in st.session_state:
    st.session_state.context_history = []

@st.cache_resource
def load_asr():
    return WhisperModel("small", device="cpu", compute_type="int8")

with st.sidebar:
    st.header("Local AI settings")
    ollama_base_url = st.text_input(
        "Ollama API URL",
        value=os.getenv("OLLAMA_BASE_URL", "http://localhost:11434/v1"),
    )
    ollama_model = st.text_input(
        "Ollama model",
        value=os.getenv("OLLAMA_MODEL", "qwen2.5:14b"),
    )
    context_turns = st.slider("Context turns", min_value=1, max_value=6, value=3)
    if st.button("Clear booth memory"):
        st.session_state.context_history = []
        st.rerun()

direction = st.radio(
    "Interpretation direction",
    ["Arabic → English", "English → Arabic"],
    horizontal=True,
)
audio_value = st.audio_input("Record speech segment")

if audio_value:
    asr_model = load_asr()
    client = OpenAI(base_url=ollama_base_url, api_key="ollama")

    with tempfile.NamedTemporaryFile(delete=False, suffix=".wav") as temporary_file:
        temporary_file.write(audio_value.getvalue())
        audio_path = temporary_file.name

    try:
        with st.spinner("Transcribing and interpreting…"):
            source_language = "ar" if direction.startswith("Arabic") else "en"
            segments, _ = asr_model.transcribe(
                audio_path,
                language=source_language,
                vad_filter=True,
            )
            transcript = " ".join(segment.text.strip() for segment in segments).strip()

            if not transcript:
                st.warning("No speech was detected in the recording.")
                st.stop()

            recent_context = "\n".join(
                st.session_state.context_history[-context_turns:]
            )
            system_prompt = f"""You are a professional consecutive conference interpreter
working from {direction}.

Translate only the NEW UTTERANCE into natural, spoken target language.
Use PREVIOUS CONTEXT only to resolve pronouns and maintain topic continuity.
Do not re-translate the previous context. Preserve names, numbers, modality,
and degree of certainty. Output only the spoken interpretation, with no notes,
labels, brackets, or explanations."""

            user_payload = (
                f"PREVIOUS CONTEXT:\n{recent_context or 'None'}\n\n"
                f"NEW UTTERANCE:\n{transcript}"
            )

            response = client.chat.completions.create(
                model=ollama_model,
                messages=[
                    {"role": "system", "content": system_prompt},
                    {"role": "user", "content": user_payload},
                ],
                temperature=0.2,
            )
            interpretation = (response.choices[0].message.content or "").strip()

            if not interpretation:
                st.error("Ollama returned no interpretation.")
                st.stop()

            st.session_state.context_history.append(
                f"Source: {transcript} | Target: {interpretation}"
            )

        st.subheader("Transcript")
        st.write(transcript)
        st.subheader("Interpretation")
        st.success(interpretation)

    except Exception as exc:
        st.error(
            "The local interpretation workflow failed. Check that Ollama is running, "
            f"the selected model is installed, and Faster-Whisper is available. Details: {exc}"
        )
    finally:
        try:
            os.unlink(audio_path)
        except OSError:
            pass

with st.expander(f"Booth context memory — last {context_turns} turns"):
    if st.session_state.context_history:
        for item in st.session_state.context_history[-context_turns:]:
            st.write(item)
    else:
        st.info("No interpretation turns recorded yet.")
