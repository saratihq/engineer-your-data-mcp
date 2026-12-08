"""
Workspace confinement: every caller-supplied path must resolve inside WORKSPACE_PATH.
"""

import os
from pathlib import Path

DEFAULT_WORKSPACE = "~/Documents"


class WorkspaceError(ValueError):
    """A caller-supplied path is invalid or resolves outside the workspace."""


def workspace_root() -> Path:
    """The real (symlink-free) workspace directory, read from WORKSPACE_PATH."""
    raw = os.environ.get("WORKSPACE_PATH") or DEFAULT_WORKSPACE
    root = os.path.realpath(os.path.expanduser(raw))
    if not os.path.isdir(root):
        raise WorkspaceError(f"Workspace directory does not exist: {raw}")
    if os.path.dirname(root) == root:
        raise WorkspaceError("Refusing to use the filesystem root as the workspace")
    return Path(root)


def is_inside(root: Path, path: str) -> bool:
    try:
        return os.path.commonpath([str(root), path]) == str(root)
    except ValueError:  # different drives on Windows, or mixed abs/rel
        return False


def resolve_in_workspace(user_path: str) -> Path:
    """
    Resolve a workspace-relative (or absolute) path, following every symlink,
    including a dangling one at the end, and reject it if it leaves the workspace.
    """
    if not isinstance(user_path, str) or not user_path or "\x00" in user_path:
        raise WorkspaceError("Invalid path")
    root = workspace_root()
    real = os.path.realpath(os.path.join(root, user_path))
    if not is_inside(root, real):
        raise WorkspaceError(f"Path is outside the workspace: {user_path}")
    return Path(real)


def check_pattern(pattern: str) -> str:
    """
    Accept a glob pattern only if it stays below the directory it is applied to:
    not absolute, no drive, and no '..' segment (with either slash).
    """
    if not isinstance(pattern, str) or not pattern or "\x00" in pattern:
        raise WorkspaceError("Invalid pattern")
    parts = pattern.replace("\\", "/").split("/")
    if pattern.startswith(("/", "\\")) or ".." in parts or (len(pattern) > 1 and pattern[1] == ":"):
        raise WorkspaceError(f"Pattern must stay inside the directory: {pattern}")
    return pattern
