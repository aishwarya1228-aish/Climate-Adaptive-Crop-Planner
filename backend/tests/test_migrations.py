"""Alembic migration verification against a throwaway SQLite database."""
import os
import subprocess
import sys
from pathlib import Path

BACKEND = Path(__file__).resolve().parents[1]


def test_alembic_upgrade_head(tmp_path):
    db_file = tmp_path / "migration_check.db"
    env = dict(os.environ)
    env["DATABASE_URL"] = f"sqlite:///{db_file}"
    result = subprocess.run(
        [sys.executable, "-m", "alembic", "upgrade", "head"],
        cwd=str(BACKEND), env=env, capture_output=True, text=True, timeout=180,
    )
    assert result.returncode == 0, result.stdout + result.stderr
    assert db_file.exists()

    downgrade = subprocess.run(
        [sys.executable, "-m", "alembic", "downgrade", "base"],
        cwd=str(BACKEND), env=env, capture_output=True, text=True, timeout=180,
    )
    assert downgrade.returncode == 0, downgrade.stdout + downgrade.stderr
