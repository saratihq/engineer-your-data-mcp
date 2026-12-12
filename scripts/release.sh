#!/bin/sh
# The owner's release of engineer-your-data in one command: a GitHub release, whose workflow publishes to PyPI, then
# the official MCP Registry. Run by the owner, from a clean checkout of main once the version bump is merged
# (RELEASING.md):
#   sh scripts/release.sh
#
# PyPI publishing is .github/workflows/release.yml, which runs when a GitHub release is published (Trusted Publishing,
# no token). The registry was a separate manual step, and nothing checked that it was done: AgentReady 0.1.4 reached
# npm while its registry entry stayed at 0.1.2. Here it is not a step to remember, and the release is not done until
# PyPI and the registry both have the version.
#
# 1. Refuses unless server.json's version and packages[].version are pyproject.toml's, and the version is a plain
#    X.Y.Z (pre-, post- and dev releases are published by hand).
# 2. GitHub release: unless PyPI already has the version or release vX.Y.Z exists, refuses unless the checkout is clean
#    and HEAD is origin/main, then publishes release vX.Y.Z at HEAD, which starts the PyPI workflow.
# 3. Waits up to 10 minutes for PyPI to have the version: the registry checks the PyPI package before listing it.
# 4. The registry: logs in with the sarati.io key and publishes server.json, unless the registry already has it.
# 5. Reads both back and fails unless both have the version.
# Each step skips what is already there, so after any failure, run it again.
set -eu
cd "$(dirname "$0")/.."   # the repo root, where pyproject.toml and server.json are

version=$(python3 -c 'import tomllib; print(tomllib.load(open("pyproject.toml", "rb"))["project"]["version"])')
case "$version" in
  *[!0-9.]*) echo "$version is not a plain X.Y.Z release. Publish pre-, post- and dev releases by hand." >&2; exit 1 ;;
esac
python3 -c '
import json, sys
s, v = json.load(open("server.json")), sys.argv[1]
stale = sorted({s["version"], *(p["version"] for p in s["packages"])} - {v})
if stale:
    sys.exit("server.json has " + ", ".join(stale) + ", pyproject.toml has " + v + ": bump server.json first")
' "$version"
pkg=$(python3 -c 'import json; print(json.load(open("server.json"))["packages"][0]["identifier"])')   # engineer-your-data
entry=$(python3 -c 'import json; print(json.load(open("server.json"))["name"])')                       # io.sarati/engineer-your-data
api="https://registry.modelcontextprotocol.io/v0.1/servers/$(printf %s "$entry" | sed 's|/|%2F|')"
tag="v$version"   # release.yml refuses a tag other than v<pyproject version>

on_pypi() { curl -sf -o /dev/null "https://pypi.org/pypi/$pkg/$version/json"; }
on_registry() { curl -sf -o /dev/null "$api/versions/$version"; }

if on_pypi; then
  echo "PyPI already has $pkg $version"
else
  if gh release view "$tag" > /dev/null 2>&1; then
    echo "GitHub release $tag already exists"
  else
    git fetch --quiet origin main
    [ -z "$(git status --porcelain)" ] || { echo "The checkout has uncommitted or untracked files: commit or remove them first." >&2; exit 1; }
    commit=$(git rev-parse HEAD)
    [ "$commit" = "$(git rev-parse origin/main)" ] || { echo "HEAD is not origin/main: release the merged main, so $tag is a commit on main." >&2; exit 1; }
    gh release create "$tag" --target "$commit" --title "$version" --generate-notes
  fi
  echo "Waiting for PyPI to have $pkg $version (its release workflow takes about a minute)"
  tries=0
  until on_pypi; do
    tries=$((tries + 1))
    [ "$tries" -le 40 ] || { echo "PyPI still lacks $pkg $version after 10 minutes. Check the workflow (gh run list --workflow release.yml), then run this again." >&2; exit 1; }
    sleep 15
  done
fi

if on_registry; then
  echo "The MCP Registry already has $entry $version"
else
  command -v mcp-publisher > /dev/null || { echo "No mcp-publisher: brew install mcp-publisher" >&2; exit 1; }
  key="$HOME/.mcp-registry-sarati.pem"
  [ -f "$key" ] || { echo "No $key, the sarati.io registry key: see RELEASING.md" >&2; exit 1; }
  # In the environment rather than on the command line, where other processes could read it.
  MCP_PRIVATE_KEY=$(openssl pkey -in "$key" -noout -text | grep -A3 'priv:' | tail -n +2 | tr -d ' :\n') \
    mcp-publisher login dns --domain sarati.io
  mcp-publisher publish
fi

missing=""
on_pypi || missing="PyPI"
on_registry || missing="${missing:+$missing and }the MCP Registry"
if [ -n "$missing" ]; then
  echo "Not released yet: $version is missing from $missing. Run this again in a minute." >&2
  exit 1
fi
echo "Released $version: $pkg on PyPI (GitHub release $tag) and $entry in the MCP Registry"
