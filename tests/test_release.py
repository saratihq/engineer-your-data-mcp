"""The release: one command publishes to PyPI (through a GitHub release) and to the MCP Registry.

Done as separate steps, one gets skipped: AgentReady 0.1.4 reached npm while its
registry entry kept 0.1.2. These checks keep server.json releasable and the
release documented as that one command.
"""

import json
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent


def pyproject_version() -> str:
    # A regex, not tomllib, which Python 3.10 (in CI) doesn't have.
    text = (ROOT / "pyproject.toml").read_text(encoding="utf-8")
    project = text.split("[project]", 1)[1].split("\n[", 1)[0]
    match = re.search(r'^version\s*=\s*"([^"]+)"', project, re.M)
    assert match, "pyproject.toml has no [project] version"
    return match.group(1)


def test_server_json_is_in_step_with_pyproject():
    # A release that bumps one version but not the other would list a package version that doesn't exist.
    server = json.loads((ROOT / "server.json").read_text(encoding="utf-8"))
    version = pyproject_version()
    assert server["version"] == version
    assert [(p["identifier"], p["version"]) for p in server["packages"]] == [("engineer-your-data", version)]
    assert len(server["description"]) <= 100  # the registry's limit


def test_readme_names_the_registry_entry():
    # The registry lists a PyPI package only if its description (this README) carries the entry's name.
    server = json.loads((ROOT / "server.json").read_text(encoding="utf-8"))
    assert f"mcp-name: {server['name']}" in (ROOT / "README.md").read_text(encoding="utf-8")


def test_release_is_the_one_command():
    releasing = (ROOT / "RELEASING.md").read_text(encoding="utf-8")
    assert (ROOT / "scripts" / "release.sh").is_file()
    assert "sh scripts/release.sh" in releasing
    for doc in ("RELEASING.md", "README.md", "CONTRIBUTING.md"):
        text = (ROOT / doc).read_text(encoding="utf-8")
        for block in re.findall(r"^```[^\n]*\n(.*?)^```", text, re.M | re.S):
            assert not re.search(r"\bmcp-publisher publish\b|\btwine upload\b", block), f"{doc}: a publish step of its own"
