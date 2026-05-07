"""Tests for AI Guard helpers and config export/import."""

from __future__ import annotations

import platform
from pathlib import Path

import pytest

from focusguard.ai.prompting import parse_suggestions
from focusguard.db.repository import FocusRepository
from focusguard.security.secrets_store import decrypt_bytes, encrypt_bytes


def build_repo(tmp_path: Path) -> FocusRepository:
    """Build repository instance in a temp folder."""
    tmp_path.mkdir(parents=True, exist_ok=True)
    db_path = tmp_path / "test.db"
    schema_path = Path(__file__).resolve().parents[1] / "src" / "focusguard" / "db" / "schema.sql"
    return FocusRepository(db_path, schema_path)


def test_parse_suggestions_code_fence() -> None:
    """Should parse JSON in code fence."""
    text = """```json
{"apps":["steam.exe"],"sites":["instagram.com"],"keywords":["reels"],"categories":["Social Media"],"rationale":"test"}
```"""
    s = parse_suggestions(text)
    assert "steam.exe" in s.apps
    assert "instagram.com" in s.sites
    assert "reels" in s.keywords
    assert "Social Media" in s.categories


def test_export_import_config_roundtrip(tmp_path: Path) -> None:
    """Exported config should import back correctly (excluding secrets)."""
    repo = build_repo(tmp_path)
    repo.set_apps(["steam.exe"])
    repo.set_sites(["instagram.com"])
    repo.set_keywords(["reels"])
    repo.set_block_schedules([{"rule_type": "everyday", "days_csv": None, "start_time": "09:00", "end_time": "17:00", "start_datetime": None, "end_datetime": None}])
    repo.set_ai_guard_state(enabled=True, provider="openai", model="gpt-5.4-mini", api_key_encrypted=None, blocked_categories=["Social Media"])

    exported = repo.export_config()
    assert isinstance(exported, dict)
    repo2 = build_repo(tmp_path / "b")
    repo2.import_config(exported)
    assert repo2.get_active_apps() == ["steam.exe"]
    assert repo2.get_active_sites() == ["instagram.com"]
    assert repo2.get_active_keywords() == ["reels"]
    ai2 = repo2.get_ai_guard_state()
    assert ai2["enabled"] is True
    assert ai2["provider"] == "openai"
    assert ai2["model"] == "gpt-5.4-mini"
    assert "Social Media" in (ai2["blocked_categories"] or [])


@pytest.mark.skipif(platform.system().lower() != "windows", reason="DPAPI only on Windows")
def test_dpapi_encrypt_decrypt_roundtrip() -> None:
    """DPAPI should encrypt/decrypt roundtrip."""
    secret = b"hello-focusguard"
    enc = encrypt_bytes(secret)
    assert enc != secret
    dec = decrypt_bytes(enc)
    assert dec == secret

