"""Prompt building and response parsing for AI Guard suggestions."""

from __future__ import annotations

import json
from dataclasses import dataclass


@dataclass(frozen=True)
class Suggestions:
    """Parsed AI Guard suggestions payload."""

    apps: list[str]
    sites: list[str]
    keywords: list[str]
    categories: list[str]
    rationale: str | None = None


def build_prompt(context: dict[str, object]) -> str:
    """Build an instruction prompt for providers."""
    return "\n".join(
        [
            "You are FocusGuard AI Guard.",
            "",
            "Task:",
            "- Return block suggestions based on the provided context.",
            "- If the user selected categories, prioritize maximizing blocks for those categories.",
            "- Use the last-24h process list to identify relevant apps to block for the selected categories.",
            "- If selected_categories is non-empty, DO NOT include unrelated categories or unrelated items.",
            "",
            "Output format (STRICT):",
            "- Return ONLY valid JSON. No markdown, no code fences, no extra text.",
            "- Schema:",
            '  {"apps":[...], "sites":[...], "keywords":[...], "categories":[...], "rationale":"..."}',
            "",
            "Output rules:",
            "- apps: process names like 'steam.exe' or 'pioneergames.exe'. Prefer selecting from the provided process lists.",
            "- sites: domains like 'instagram.com' (no protocol, no path).",
            "- keywords: short phrases relevant to blocking content for the selected categories.",
            "- categories: echo ONLY categories that were selected by the user (or [] if none).",
            "- apps/sites/keywords must be directly relevant to selected_categories when selected_categories is non-empty.",
            "- If you find 0 relevant results, return empty arrays: {\"apps\":[],\"sites\":[],\"keywords\":[],\"categories\":[],\"rationale\":\"\"}",
            "",
            "Context JSON:",
            json.dumps(context, ensure_ascii=False),
        ]
    )


def parse_suggestions(payload_text: str) -> Suggestions:
    """Parse provider response text into Suggestions."""
    text = payload_text.strip()
    # Allow models that wrap JSON in code fences.
    if text.startswith("```"):
        text = text.strip("`")
        if text.lower().startswith("json"):
            text = text[4:].strip()
    obj = json.loads(text)
    return Suggestions(
        apps=_norm_list(obj.get("apps")),
        sites=_norm_list(obj.get("sites")),
        keywords=_norm_list(obj.get("keywords")),
        categories=_norm_list(obj.get("categories")),
        rationale=str(obj.get("rationale")) if obj.get("rationale") is not None else None,
    )


def _norm_list(value: object) -> list[str]:
    """Normalize lists into cleaned string lists."""
    if not isinstance(value, list):
        return []
    out: list[str] = []
    for item in value:
        if isinstance(item, str) and item.strip():
            out.append(item.strip())
    # stable unique case-insensitive
    seen: set[str] = set()
    result: list[str] = []
    for x in out:
        k = x.lower()
        if k in seen:
            continue
        seen.add(k)
        result.append(x)
    return result

