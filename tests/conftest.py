"""Pytest fixtures ensuring deterministic runs regardless of host/CI environment variables."""

from __future__ import annotations

import pytest


@pytest.fixture(autouse=True)
def _isolate_ci_env(monkeypatch: pytest.MonkeyPatch) -> None:
    for var in ("GITHUB_REPOSITORY", "GITHUB_REPOSITORY_OWNER", "CIANEL_SITE_URL", "CIANEL_BASE_PATH"):
        monkeypatch.delenv(var, raising=False)
