import tempfile

import pytest


@pytest.fixture(autouse=True)
def _workspace_is_tempdir(monkeypatch):
    """Existing tests write under the system temp dir; make that the workspace."""
    monkeypatch.setenv("WORKSPACE_PATH", tempfile.gettempdir())
