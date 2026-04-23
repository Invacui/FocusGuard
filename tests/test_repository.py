"""Repository behavior tests."""

from pathlib import Path

from focusguard.db.repository import FocusRepository


# Create repository instance backed by temp DB for tests.
def build_repo(tmp_path: Path) -> FocusRepository:
    """Build test repository from fixture temp directory."""
    db_path = tmp_path / "test.db"
    schema_path = Path(__file__).resolve().parents[1] / "src" / "focusguard" / "db" / "schema.sql"
    return FocusRepository(db_path, schema_path)


# Verify app and site upsert behavior.
def test_repository_set_and_get(tmp_path: Path) -> None:
    """Repository should persist and return active values."""
    repo = build_repo(tmp_path)
    repo.set_apps(["steam.exe", "arcraider.exe"])
    repo.set_sites(["9gag.com", "instagram.com"])
    repo.set_keywords(["viral video", "streaming free"])
    assert sorted(repo.get_active_apps()) == ["arcraider.exe", "steam.exe"]
    assert sorted(repo.get_active_sites()) == ["9gag.com", "instagram.com"]
    assert sorted(repo.get_active_keywords()) == ["streaming free", "viral video"]


# Verify schedule replacement behavior.
def test_repository_schedules(tmp_path: Path) -> None:
    """Repository should replace schedules on set."""
    repo = build_repo(tmp_path)
    repo.set_schedules([(0, "20:00", "21:00"), (2, "20:00", "21:00")])
    rows = repo.get_schedules()
    assert len(rows) == 2
