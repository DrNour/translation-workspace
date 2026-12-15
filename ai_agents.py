"""Local two-agent translation workflow for LinguaDesk using Ollama."""
import json
import requests


def _call_ollama(base_url, model, system_prompt, user_prompt):
    response = requests.post(
        f"{base_url.rstrip('/')}/chat/completions",
        headers={"Content-Type": "application/json"},
        json={"model": model, "messages": [
            {"role": "system", "content": system_prompt},
            {"role": "user", "content": user_prompt},
        ], "temperature": 0.2},
        timeout=180,
    )
    response.raise_for_status()
    try:
        return response.json()["choices"][0]["message"]["content"].strip()
    except (KeyError, IndexError, TypeError) as exc:
        raise ValueError("Ollama returned no usable response.") from exc


def translator_agent(source, target_language, genre, glossary, tm_context, corpus_context, base_url, model):
    prompt = f"""Translate the SOURCE into {target_language} for the {genre} domain.
Preserve meaning, facts, names, numbers, placeholders, register, and certainty.
Use the approved glossary. Return only the translation.

APPROVED GLOSSARY:
{json.dumps(glossary, ensure_ascii=False)}
TRANSLATION MEMORY:
{tm_context or "None"}
CORPUS:
{corpus_context or "None"}
SOURCE:
{source}"""
    return _call_ollama(
        base_url, model,
        "You are LinguaDesk's professional Translator Agent.",
        prompt,
    )


def reviewer_editor_agent(source, draft, target_language, genre, glossary, base_url, model):
    prompt = f"""You are LinguaDesk's Reviewer–Editor Agent.
Compare SOURCE and DRAFT, identify errors, and revise the draft.
Return valid JSON with exactly:
{{"accuracy_score": 1, "issues_found": [], "suggested_fixes": [], "final_translation": ""}}
Use an integer score from 1 to 10. Score semantic accuracy more heavily than stylistic preference. Return only the JSON.

TARGET LANGUAGE: {target_language}
DOMAIN: {genre}
APPROVED GLOSSARY:
{json.dumps(glossary, ensure_ascii=False)}
SOURCE:
{source}
DRAFT:
{draft}"""
    raw = _call_ollama(
        base_url, model,
        "You are an MQM-informed translation reviewer and senior editor.",
        prompt,
    )
    try:
        result = json.loads(raw)
    except json.JSONDecodeError as exc:
        raise ValueError("Reviewer Agent returned invalid JSON. Try the workflow again.") from exc
    for key in ("accuracy_score", "issues_found", "suggested_fixes", "final_translation"):
        if key not in result:
            raise ValueError(f"Reviewer Agent response is missing: {key}.")
    return result


def run_two_agent_workflow(source, target_language, genre, glossary, tm_context, corpus_context, base_url, model):
    draft = translator_agent(source, target_language, genre, glossary, tm_context, corpus_context, base_url, model)
    review = reviewer_editor_agent(source, draft, target_language, genre, glossary, base_url, model)
    return {"draft": draft, "review": review, "final_translation": review["final_translation"]}
