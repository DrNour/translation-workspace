"""Two-agent translation workflow for LinguaDesk.

Agent 1 (Translator) creates a draft.
Agent 2 (Reviewer–Editor) audits the draft and returns the final translation.
The module is provider-agnostic and uses LinguaDesk's existing Responses API settings.
"""

import json
import requests


def _output_text(payload):
    if payload.get("output_text"):
        return payload["output_text"].strip()
    for item in payload.get("output", []):
        for content in item.get("content", []):
            if content.get("text"):
                return content["text"].strip()
    raise ValueError("The AI service returned no text.")


def _call_responses(api_key, model, instructions, prompt):
    response = requests.post(
        "https://api.openai.com/v1/responses",
        headers={
            "Authorization": f"Bearer {api_key}",
            "Content-Type": "application/json",
        },
        json={
            "model": model,
            "instructions": instructions,
            "input": prompt,
            "store": False,
        },
        timeout=90,
    )
    response.raise_for_status()
    return _output_text(response.json())


def translator_agent(
    source,
    target_language,
    genre,
    glossary,
    tm_context,
    corpus_context,
    api_key,
    model,
):
    """Create the first translation draft."""
    prompt = f"""Translate the SOURCE into {target_language} for the {genre} domain.

Use the approved glossary when applicable. Preserve meaning, facts, names,
numbers, placeholders, formatting, register, and degree of certainty.
Do not add or omit information. Return only the translation.

APPROVED GLOSSARY:
{json.dumps(glossary, ensure_ascii=False)}

TRANSLATION-MEMORY CONTEXT:
{tm_context or "None"}

CORPUS CONTEXT:
{corpus_context or "None"}

SOURCE:
{source}"""
    return _call_responses(
        api_key,
        model,
        "You are LinguaDesk's professional Translator Agent.",
        prompt,
    )


def reviewer_editor_agent(
    source,
    draft,
    target_language,
    genre,
    glossary,
    api_key,
    model,
):
    """Audit the draft, then revise it into a final translation."""
    prompt = f"""You are LinguaDesk's Reviewer–Editor Agent.

Compare SOURCE and DRAFT. Identify mistranslation, omission, addition,
terminology, number, placeholder, grammar, register, and fluency problems.
Then produce a corrected final translation.

Return valid JSON with exactly these keys:
{{
  "accuracy_score": 1,
  "issues_found": [],
  "suggested_fixes": [],
  "final_translation": ""
}}

Use an integer accuracy_score from 1 to 10. If the draft is already accurate,
keep its meaning and make only necessary edits. The final_translation must be
only the polished translation, with no commentary.

TARGET LANGUAGE: {target_language}
DOMAIN: {genre}
APPROVED GLOSSARY:
{json.dumps(glossary, ensure_ascii=False)}

SOURCE:
{source}

DRAFT:
{draft}"""
    raw = _call_responses(
        api_key,
        model,
        "You are an MQM-informed translation reviewer and senior editor.",
        prompt,
    )
    try:
        result = json.loads(raw)
    except json.JSONDecodeError as exc:
        raise ValueError("Reviewer Agent returned invalid JSON.") from exc

    required = {"accuracy_score", "issues_found", "suggested_fixes", "final_translation"}
    missing = required.difference(result)
    if missing:
        raise ValueError(f"Reviewer Agent response is missing: {', '.join(sorted(missing))}.")
    if not isinstance(result["final_translation"], str) or not result["final_translation"].strip():
        raise ValueError("Reviewer Agent returned an empty final translation.")
    return result


def run_two_agent_workflow(
    source,
    target_language,
    genre,
    glossary,
    tm_context,
    corpus_context,
    api_key,
    model,
):
    """Run Translator Agent → Reviewer–Editor Agent."""
    draft = translator_agent(
        source, target_language, genre, glossary, tm_context, corpus_context, api_key, model
    )
    review = reviewer_editor_agent(
        source, draft, target_language, genre, glossary, api_key, model
    )
    return {
        "draft": draft,
        "review": review,
        "final_translation": review["final_translation"],
    }
