# Releasing Engineer Your Data

A release puts one version in two places, and it isn't done until both have it:

- **PyPI**: `engineer-your-data`, which `uvx` and `pip` install. [`.github/workflows/release.yml`](https://github.com/saratihq/engineer-your-data-mcp/blob/main/.github/workflows/release.yml) publishes it when a GitHub release `vX.Y.Z` is published. It uses Trusted Publishing, so there is no token to keep.
- **The official MCP Registry**: `io.sarati/engineer-your-data`, from [`server.json`](https://github.com/saratihq/engineer-your-data-mcp/blob/main/server.json). The registry lists a version only once PyPI has it, and only if the package's README carries `mcp-name: io.sarati/engineer-your-data`.

One command does both: `sh scripts/release.sh`. Before it existed, the registry was a separate manual step, and AgentReady 0.1.4 reached npm while its registry entry stayed at 0.1.2.

## Each release

1. On a branch, set the new version in `pyproject.toml` and in both `version` fields of `server.json`. `tests/test_release.py` fails while they differ.
2. Open a pull request, wait for CI, and merge it.
3. From a clean checkout of `main` that matches origin:

   ```bash
   git switch main && git pull && sh scripts/release.sh
   ```

The script:

- refuses unless `server.json`'s versions are `pyproject.toml`'s, and refuses anything but a plain `X.Y.Z`;
- **GitHub release**: unless PyPI already has the version or the release exists, refuses unless the checkout is clean and `HEAD` is `origin/main`, then publishes release `vX.Y.Z` at `HEAD`, which starts the PyPI workflow;
- **PyPI**: waits up to 10 minutes for the workflow to publish the version;
- **the registry**: unless the registry already has the version, logs in with the `sarati.io` key and runs `mcp-publisher publish`;
- reads both back and fails unless both have the version.

Each step skips what is already done, so after any failure, fix the cause and run it again.

Check the result:

```bash
curl -s https://pypi.org/pypi/engineer-your-data/json | python3 -c 'import json, sys; print(json.load(sys.stdin)["info"]["version"])'
curl -s "https://registry.modelcontextprotocol.io/v0.1/servers?search=io.sarati/engineer-your-data&version=latest"
```

## One-time setup on a machine

- **gh**: `gh auth login` as an account that can publish releases in `saratihq/engineer-your-data-mcp`.
- **mcp-publisher**: `brew install mcp-publisher`.
- **The registry key**: `~/.mcp-registry-sarati.pem`, the Ed25519 key for the `sarati.io` namespace. AgentReady and TrackCheck publish with the same key. Its public half is a TXT record on the apex `sarati.io`. Only for a new key:

  ```bash
  openssl genpkey -algorithm Ed25519 -out ~/.mcp-registry-sarati.pem
  echo "v=MCPv1; k=ed25519; p=$(openssl pkey -in ~/.mcp-registry-sarati.pem -pubout -outform DER | tail -c 32 | base64)"
  # Put that line in a TXT record on sarati.io (not a subdomain) and wait for: dig TXT sarati.io +short
  ```

The key stays on the owner's machine rather than in a GitHub secret, where any workflow change could read it and publish under `io.sarati` for all three products.
