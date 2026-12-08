"""Regression tests for CVE-2026-7214: file tools must stay inside WORKSPACE_PATH."""

import json
import os
import sys

import pytest

from src.tools.file_operations import FileInfoTool, ListFilesTool, ReadFileTool, WriteFileTool
from src.utils.workspace import WorkspaceError, resolve_in_workspace

posix_only = pytest.mark.skipif(sys.platform == "win32", reason="symlinks need privileges on Windows")


@pytest.fixture
def layout(tmp_path, monkeypatch):
    ws, outside = tmp_path / "ws", tmp_path / "outside"
    (ws / "sub").mkdir(parents=True)
    outside.mkdir()
    (ws / "sub" / "in.csv").write_text("a,b\n1,2\n")
    (outside / "secret.csv").write_text("s\n42\n")
    monkeypatch.setenv("WORKSPACE_PATH", str(ws))
    monkeypatch.chdir(tmp_path)  # relative paths must resolve against the workspace, not cwd
    return ws, outside


ESCAPES = ["../outside/secret.csv", "sub/../../outside/secret.csv"]


@pytest.mark.parametrize("tool_cls", [ReadFileTool, FileInfoTool])
@pytest.mark.parametrize("path", ESCAPES + ["ABSOLUTE"])
async def test_read_tools_reject_escapes(layout, tool_cls, path):
    ws, outside = layout
    if path == "ABSOLUTE":
        path = str(outside / "secret.csv")
    result = await tool_cls().safe_execute(file_path=path)
    assert result["success"] is False
    assert "outside the workspace" in result["error"]


async def test_relative_and_absolute_inside_paths_work(layout):
    ws, _ = layout
    for path in ["sub/in.csv", str(ws / "sub" / "in.csv"), "sub/../sub/in.csv"]:
        result = await ReadFileTool().safe_execute(file_path=path)
        assert result["success"] is True, result
        assert result["result"]["data"] == [{"a": 1, "b": 2}]


@pytest.mark.parametrize("path", ["../outside/new.json", "ABSOLUTE"])
async def test_write_rejects_escapes_and_creates_nothing(layout, path):
    ws, outside = layout
    if path == "ABSOLUTE":
        path = str(outside / "new.json")
    result = await WriteFileTool().safe_execute(file_path=path, data={"x": 1})
    assert result["success"] is False
    assert not (outside / "new.json").exists()


async def test_write_bad_extension_creates_no_directories(layout):
    ws, _ = layout
    result = await WriteFileTool().safe_execute(file_path="newdir/x.unknown", data=[{"a": 1}])
    assert result["success"] is False
    assert not (ws / "newdir").exists()


async def test_write_inside_creates_parents(layout):
    ws, _ = layout
    result = await WriteFileTool().safe_execute(file_path="out/deep/x.json", data={"x": 1})
    assert result["success"] is True
    assert json.loads((ws / "out" / "deep" / "x.json").read_text()) == {"x": 1}


@pytest.mark.parametrize("directory", ["..", "../outside", "ABSOLUTE"])
async def test_list_rejects_escaping_directory(layout, directory):
    ws, outside = layout
    if directory == "ABSOLUTE":
        directory = str(outside)
    result = await ListFilesTool().safe_execute(directory=directory)
    assert result["success"] is False
    assert "outside the workspace" in result["error"]


@pytest.mark.parametrize("recursive", [False, True])
@pytest.mark.parametrize("pattern", ["../outside/*", "../*/*.csv", "../**/*", "sub/../../outside/*", "..\\outside\\*", "/etc/*", "C:*"])
async def test_list_pattern_cannot_leave_directory(layout, pattern, recursive):
    result = await ListFilesTool().safe_execute(directory=".", pattern=pattern, recursive=recursive)
    assert result["success"] is False
    assert "must stay inside the directory" in result["error"]


@pytest.mark.parametrize("pattern,recursive", [("*.csv", True), ("sub/*.csv", False), ("**/*.csv", False)])
async def test_list_patterns_below_the_directory_still_work(layout, pattern, recursive):
    result = await ListFilesTool().safe_execute(directory=".", pattern=pattern, recursive=recursive)
    assert result["success"] is True, result
    assert [f["name"] for f in result["result"]["files"]] == ["in.csv"]


async def test_list_defaults_to_the_workspace(layout):
    result = await ListFilesTool().safe_execute(recursive=True)
    assert result["success"] is True, result
    assert [f["name"] for f in result["result"]["files"]] == ["in.csv"]


@posix_only
async def test_symlinks_pointing_out_are_refused(layout):
    ws, outside = layout
    os.symlink(outside / "secret.csv", ws / "link.csv")
    os.symlink(outside, ws / "linkdir")
    os.symlink(outside / "planted.json", ws / "dangling.json")  # target does not exist yet

    for path in ["link.csv", "linkdir/secret.csv"]:
        assert (await ReadFileTool().safe_execute(file_path=path))["success"] is False
        assert (await FileInfoTool().safe_execute(file_path=path))["success"] is False
    assert (await ListFilesTool().safe_execute(directory="linkdir"))["success"] is False

    write = await WriteFileTool().safe_execute(file_path="dangling.json", data={"x": 1})
    assert write["success"] is False
    assert not (outside / "planted.json").exists()
    write = await WriteFileTool().safe_execute(file_path="linkdir/new.json", data={"x": 1})
    assert write["success"] is False

    listed = await ListFilesTool().safe_execute(directory=".", recursive=True)
    names = [f["name"] for f in listed["result"]["files"]]
    assert "link.csv" not in names and "secret.csv" not in names


@posix_only
async def test_symlink_inside_workspace_is_allowed(layout):
    ws, _ = layout
    os.symlink(ws / "sub" / "in.csv", ws / "alias.csv")
    assert (await ReadFileTool().safe_execute(file_path="alias.csv"))["success"] is True


def test_workspace_itself_may_be_a_symlink(tmp_path, monkeypatch):
    real = tmp_path / "real"
    real.mkdir()
    (tmp_path / "ws").symlink_to(real) if sys.platform != "win32" else pytest.skip()
    monkeypatch.setenv("WORKSPACE_PATH", str(tmp_path / "ws"))
    assert resolve_in_workspace("a.csv") == real.resolve() / "a.csv"


def test_tilde_in_workspace_path_is_expanded(tmp_path, monkeypatch):
    monkeypatch.setenv("HOME", str(tmp_path))
    monkeypatch.setenv("USERPROFILE", str(tmp_path))
    (tmp_path / "data").mkdir()
    monkeypatch.setenv("WORKSPACE_PATH", "~/data")
    assert resolve_in_workspace("x.csv") == (tmp_path / "data").resolve() / "x.csv"


@pytest.mark.parametrize("bad", ["", "a\x00b"])
def test_invalid_paths(layout, bad):
    with pytest.raises(WorkspaceError):
        resolve_in_workspace(bad)


def test_missing_workspace_and_filesystem_root_are_refused(tmp_path, monkeypatch):
    monkeypatch.setenv("WORKSPACE_PATH", str(tmp_path / "nope"))
    with pytest.raises(WorkspaceError):
        resolve_in_workspace("a.csv")
    monkeypatch.setenv("WORKSPACE_PATH", os.path.abspath(os.sep))
    with pytest.raises(WorkspaceError):
        resolve_in_workspace("a.csv")


@pytest.mark.skipif(sys.platform != "win32", reason="Windows drive and UNC paths")
@pytest.mark.parametrize("path", ["C:\\Windows\\win.ini", "D:foo.csv", "\\\\server\\share\\x.csv"])
def test_windows_drive_and_unc_paths(layout, path):
    with pytest.raises(WorkspaceError):
        resolve_in_workspace(path)


def test_server_starts_without_a_workspace(tmp_path, monkeypatch, caplog):
    """Only the file tools need the workspace; a missing one must not stop the server."""
    from src.server import log_workspace

    monkeypatch.setenv("WORKSPACE_PATH", str(tmp_path / "missing"))
    log_workspace()  # must not raise
    assert "does not exist" in caplog.text


@posix_only
async def test_symlink_loop_does_not_hide_a_link_pointing_out(layout):
    """Before Python 3.13, realpath stopped at a loop and left the rest unresolved."""
    ws, outside = layout
    os.symlink("loop", ws / "loop")
    os.symlink(outside, ws / "outdir")
    for path in ["loop/../outdir/secret.csv", "loop/x/../../outdir/secret.csv"]:
        assert (await ReadFileTool().safe_execute(file_path=path))["success"] is False
        assert (await FileInfoTool().safe_execute(file_path=path))["success"] is False
    write = await WriteFileTool().safe_execute(file_path="loop/../outdir/pwned.json", data={"x": 1})
    assert write["success"] is False
    assert not (outside / "pwned.json").exists()


@pytest.mark.parametrize("path", ["\\\\host\\share\\x.csv", "//host/share/x.csv", "\\\\?\\C:\\x.csv", "\\\\.\\pipe\\x"])
def test_network_and_device_paths_are_refused_as_text(layout, path, monkeypatch):
    import src.utils.workspace as workspace

    monkeypatch.setattr(workspace.os.path, "realpath", lambda *a, **k: pytest.fail("must not resolve"))
    with pytest.raises(WorkspaceError, match="outside the workspace"):
        resolve_in_workspace(path)


async def test_tilde_means_home_and_must_stay_inside(tmp_path, monkeypatch):
    home = tmp_path / "home"
    (home / "Documents").mkdir(parents=True)
    monkeypatch.setenv("HOME", str(home))
    monkeypatch.setenv("USERPROFILE", str(home))
    monkeypatch.setenv("WORKSPACE_PATH", str(home / "Documents"))
    write = await WriteFileTool().safe_execute(file_path="~/Documents/x.json", data={"x": 1})
    assert write["success"] is True, write
    assert (home / "Documents" / "x.json").exists()
    assert not (home / "Documents" / "~").exists()
    outside = await WriteFileTool().safe_execute(file_path="~/x.json", data={"x": 1})
    assert outside["success"] is False
    assert "outside the workspace" in outside["error"]


async def test_other_spelling_of_the_workspace_is_inside(layout):
    """macOS and Windows: a different letter case names the same folder."""
    ws, _ = layout
    upper = str(ws / "sub" / "in.csv").upper()
    if not os.path.exists(upper):
        pytest.skip("case-sensitive filesystem")
    result = await ReadFileTool().safe_execute(file_path=upper)
    assert result["success"] is True, result


@pytest.mark.parametrize("name,file_type", [("evil.py", "csv"), ("x.pth", "json"), ("run.sh", "csv"), ("config", "json")])
async def test_write_only_writes_data_files(layout, name, file_type):
    ws, _ = layout
    result = await WriteFileTool().safe_execute(file_path=name, data=[{"a": 1}], file_type=file_type)
    assert result["success"] is False
    assert "must end in" in result["error"]
    assert not (ws / name).exists()


async def test_write_accepts_text_and_tab_separated_csv(layout):
    ws, _ = layout
    for name in ["notes.txt", "table.tsv"]:
        result = await WriteFileTool().safe_execute(file_path=name, data=[{"a": 1}], file_type="csv")
        assert result["success"] is True, result
        assert (ws / name).exists()


async def test_list_with_empty_directory_lists_the_workspace(layout):
    result = await ListFilesTool().safe_execute(directory="", recursive=True)
    assert result["success"] is True, result
    assert [f["name"] for f in result["result"]["files"]] == ["in.csv"]
