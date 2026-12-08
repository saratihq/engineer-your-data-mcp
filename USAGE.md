# How to Use Engineer Your Data with Claude Desktop

## Simple 3-Step Setup

### Step 1: Install the Package

```bash
pip install engineer-your-data
```

That's it! No cloning repos, no virtual environments needed. (With [uv](https://docs.astral.sh/uv/) you can skip this step: use `"command": "uvx"` and `"args": ["engineer-your-data"]` below.)

### Step 2: Configure Claude Desktop

**Find your Claude Desktop config file:**
- **macOS**: `~/Library/Application Support/Claude/claude_desktop_config.json`
- **Windows**: `%APPDATA%\Claude\claude_desktop_config.json`

**Add this configuration:**

```json
{
  "mcpServers": {
    "engineer-your-data": {
      "command": "engineer-your-data",
      "env": {
        "WORKSPACE_PATH": "~/Documents"
      }
    }
  }
}
```

**Change the WORKSPACE_PATH** to wherever you keep your data files. The file tools can only read and write inside it.

### Step 3: Restart Claude Desktop

- Quit Claude Desktop completely (Cmd + Q on Mac)
- Reopen Claude Desktop
- Done!

## Test It Works

Try these commands in Claude:

```
List the files in my workspace
```

```
Create a sample CSV with product, price, quantity columns
```

```
Generate a data quality report for that file
```

## Common Issues

### "spawn engineer-your-data ENOENT" Error

Claude Desktop can't find the command. Find its full path:

```bash
which engineer-your-data
# on Windows: where engineer-your-data
```

Then use the full path in your config:

```json
{
  "mcpServers": {
    "engineer-your-data": {
      "command": "/full/path/to/engineer-your-data",
      "env": {
        "WORKSPACE_PATH": "~/Documents"
      }
    }
  }
}
```

### Module Not Found Errors

Make sure you installed the package:

```bash
pip install --upgrade engineer-your-data
```

If using a virtual environment, use the command from that environment:

```json
{
  "command": "/path/to/your/venv/bin/engineer-your-data"
}
```

Don't use `python -m src` as the command: it puts the current folder first on Python's import path, so a file in your workspace could run as code.

### Still Not Working?

Check the Claude Desktop logs:
```bash
# macOS
tail -f ~/Library/Logs/Claude/mcp*.log
```

Look for error messages and share them in a GitHub issue.

## What You Can Do

- **Data Quality**: Check nulls, find duplicates, validate schemas
- **Transform Data**: Filter, aggregate, join, pivot, clean
- **Visualize**: Create charts and statistical summaries
- **APIs**: Fetch data from REST APIs, monitor endpoints

## Need Help?

- **GitHub Issues**: https://github.com/saratihq/engineer-your-data-mcp/issues
- **Documentation**: Check the main README for all available tools
