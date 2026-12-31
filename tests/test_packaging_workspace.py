"""Exercise tool, project, command and output transitions with real Tk widgets."""

from __future__ import annotations

import json
import subprocess
import sys
import threading
import time
import tkinter as tk
from collections.abc import Callable, Iterator
from pathlib import Path
from tkinter import ttk
from typing import Any
from unittest.mock import Mock

import pytest

from pip_ui.models import InterpreterInfo
from pip_ui.self_update import UpgradeInfo
from pip_ui.ui.cert_tester import CertTesterDialog
from pip_ui.ui.command_form import CommandForm
from pip_ui.ui.help_panel import HelpPanel
from pip_ui.ui.main_window import MainWindow
from pip_ui.ui.pipx_apps_panel import PipxAppsPanel
from pip_ui.ui.proxy_dialog import ProxyDialog

POPULATE_HELP = HelpPanel.populate_command_help


@pytest.fixture
def workspace(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> Iterator[MainWindow]:
    monkeypatch.setattr(Path, "home", lambda: tmp_path)
    monkeypatch.chdir(tmp_path)
    interpreter = InterpreterInfo(sys.executable, "3.14", "26", True, str(tmp_path), str(tmp_path), "venv")
    monkeypatch.setattr("pip_ui.environment.InterpreterDiscovery.discover", lambda self: [interpreter])
    monkeypatch.setattr("pip_ui.ui.main_window.check_latest_version", lambda *args: None)
    monkeypatch.setattr("pip_ui.ui.main_window.detect_all_tools", lambda info, on_result: on_result("build", True))
    monkeypatch.setattr("pip_ui.ui.help_panel.HelpPanel.populate_command_help", lambda *args: None)
    window = MainWindow()
    window.update()
    assert window.command_form is not None
    yield window
    window.destroy()


def test_index_preview_copy_and_execution(workspace: MainWindow, monkeypatch: pytest.MonkeyPatch) -> None:
    window = workspace
    form = window.command_form
    assert isinstance(form, CommandForm)
    window.on_command_select("install")
    window.on_index_change("https://reader:example@packages.test/simple")
    form.raw_extra_var.set("example-package")
    shown = json.loads(form.preview_argv.get("1.0", "end"))
    assert shown[-2:] == ["--index-url", "https://<redacted>:<redacted>@packages.test/simple"]
    form.copy_command()
    assert window.clipboard_get() == form.preview_shell.get("1.0", "end-1c")
    assert "reader:" not in window.clipboard_get()
    window.apply_global_options({"g_proxy": "https://reader:example@proxy.test"})
    assert "reader" not in window.global_options_summary_var.get()
    window.apply_global_options({})
    monkeypatch.setattr("pip_ui.ui.command_form.info_dialog", Mock())
    form.copy_as_python()
    assert repr(shown[-1]) in window.clipboard_get()
    run = Mock()
    monkeypatch.setattr(window.runner, "run", run)
    monkeypatch.setattr("pip_ui.ui.main_window.confirm_dialog", lambda *args: True)
    form.do_run()
    actual = run.call_args.args[0]
    assert actual[:-1] == shown[:-1]
    assert actual[-1] == window.active_index_url
    window.on_run_done(0)
    assert window.history is not None
    assert window.history.load()[-1].argv_redacted == shown


def test_results_follow_original_project_and_arguments(
    workspace: MainWindow, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    window = workspace
    monkeypatch.setattr(window.runner, "run", Mock())
    window.on_command_select("list")
    first = window.running_context
    assert first is not None
    window.output_panel.append_stdout("Result from project A")
    other = tmp_path / "other"
    other.mkdir()
    window.workdir_var.set(str(other))
    window.on_run_done(0)
    assert "project A" not in window.output_panel.get_stdout_text()
    assert window.history is not None and window.history.load()[-1].working_directory == str(tmp_path)
    window.workdir_var.set(str(tmp_path))
    assert "project A" in window.output_panel.get_stdout_text()
    assert window.command_form is not None
    window.command_form.raw_extra_var.set("--outdated")
    assert "project A" not in window.output_panel.get_stdout_text()
    window.command_form.raw_extra_var.set("")
    assert "project A" in window.output_panel.get_stdout_text()
    assert first in window.output_cache


def test_switch_tool_during_run_and_restore(workspace: MainWindow, monkeypatch: pytest.MonkeyPatch) -> None:
    window = workspace
    monkeypatch.setattr(window.runner, "run", Mock())
    window.on_command_select("list")
    original = window.running_context
    window.tool_switcher.set_available("build", True)
    window.tool_switcher.select("build")
    assert window.active_plugin.name == "build"
    window.output_panel.append_stdout("pip packages")
    window.on_run_done(0)
    assert original in window.output_cache
    assert "pip packages" not in window.output_panel.get_stdout_text()
    window.tool_switcher.select("pip")
    window.on_command_select("list")
    assert "pip packages" in window.output_panel.get_stdout_text()
    window.toggle_help()
    assert window.help_panel is not None and window.help_panel.winfo_manager()
    window.toggle_help()
    assert not window.help_panel.winfo_manager()


def test_workspace_cache_limit_and_large_output(workspace: MainWindow, monkeypatch: pytest.MonkeyPatch) -> None:
    window = workspace
    monkeypatch.setattr(window.runner, "run", Mock())
    window.on_command_select("list")
    window.on_run_done(0)
    form = window.command_form
    assert form is not None
    for number in range(18):
        form.raw_extra_var.set(f"--path folder{number}")
        form.do_run()
        window.on_run_done(0)
    assert len(window.output_cache) == 16
    form.raw_extra_var.set("--path large")
    form.do_run()
    window.output_panel.append_stdout(("a" * 53 + "\n") * 5_000)
    key = window.running_context
    window.on_run_done(0)
    assert key not in window.output_cache
    assert len(window.output_panel.get_stdout_text()) > 270_000


def test_proxy_settings_and_certificate_selection(
    workspace: MainWindow, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    window = workspace
    window.open_proxy_dialog()
    proxy = next(child for child in window.winfo_children() if isinstance(child, ProxyDialog))
    proxy.proxy_var.set("https://example.test:8080")
    proxy.apply()
    assert window.global_options["g_proxy"] == "https://example.test:8080"
    window.open_cert_tester()
    dialog = next(child for child in window.winfo_children() if isinstance(child, CertTesterDialog))
    dialog.cert_var.set(str(tmp_path / "missing.pem"))
    dialog.test_file()
    assert "not found" in dialog.status_var.get().lower()
    cert = tmp_path / "sample.pem"
    cert.touch()
    monkeypatch.setattr(dialog, "check_cert", lambda path: (True, "verified sample"))
    dialog.cert_var.set(str(cert))
    dialog.test_file()
    assert dialog.thread is not None
    dialog.thread.join(2)
    dialog.poll()
    assert dialog.thread is None
    dialog.folder_var.set(str(tmp_path))
    dialog.scan_folder()
    assert dialog.thread is not None
    dialog.thread.join(2)
    dialog.poll()
    assert dialog.thread is None


def test_manual_update_and_saved_window(workspace: MainWindow, monkeypatch: pytest.MonkeyPatch) -> None:
    window = workspace
    message = Mock()
    monkeypatch.setattr("pip_ui.ui.main_window.info_dialog", message)
    window.manual_check_updates()
    window.handle_upgrade_result(UpgradeInfo("1", "1", False))
    assert "Up to Date" in message.call_args.args
    window.handle_upgrade_result(UpgradeInfo("1", "2", True))
    assert "2" in window.upgrade_banner_var.get()
    window.geometry("960x640")
    window.update_idletasks()
    assert window.winfo_width() == 960
    assert isinstance(window.tool_switcher.picker, ttk.Combobox)


def test_pipx_interpreter_override_in_wrapped_form(workspace: MainWindow, monkeypatch: pytest.MonkeyPatch) -> None:
    window = workspace
    monkeypatch.setattr("pip_ui.ui.pipx_apps_panel.PipxAppsPanel.refresh_apps", lambda self: None)
    monkeypatch.setattr("pip_ui.ui.pipx_python_picker.PipxPythonPicker.refresh", lambda self: None)
    window.tool_switcher.set_available("pipx", True)
    window.tool_switcher.select("pipx")
    window._on_pipx_python_change("/studio/python")
    window.on_command_select("pipx_install")
    assert isinstance(window.command_form, PipxAppsPanel)
    form = window.command_form.command_form
    form.raw_extra_var.set("demo-cli")
    assert json.loads(form.preview_argv.get("1.0", "end"))[1:4] == ["install", "--python", "/studio/python"]
    window._on_pipx_python_change("/other/python")
    assert "/other/python" in form.preview_shell.get("1.0", "end")
    assert window.effective_args("pipx_install", ["install", "--python=/explicit"]) == ["install", "--python=/explicit"]
    assert window.effective_args("pipx_list", ["list"]) == ["list"]
    window.tool_switcher.select("pip")
    assert window.interpreter_picker.winfo_manager()


def test_copy_save_and_search_current_output(
    workspace: MainWindow, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    output = workspace.output_panel
    output.append_stdout("package-one\n")
    output.append_stderr("package-two\n")
    output.search_var.set("package-")
    output.search_output()
    assert len(output.combined_text.tag_ranges("search")) == 4
    output.notebook.select(2)
    output.copy_all()
    assert output.clipboard_get().strip() == "package-two"
    target = tmp_path / "results.txt"
    monkeypatch.setattr("pip_ui.ui.output_panel.save_file_dialog", lambda *args, **kwargs: str(target))
    output.save_output()
    assert target.read_text(encoding="utf-8").strip() == "package-two"
    output.clear()
    assert not output.get_stdout_text().strip()


def test_project_and_index_changes(workspace: MainWindow, tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    window = workspace
    project = tmp_path / "studio"
    project.mkdir()
    (project / "pyproject.toml").write_text('[project]\nname="studio"\nversion="1.0"\n', encoding="utf-8")
    (project / "requirements.txt").write_text("rich\n", encoding="utf-8")
    monkeypatch.setattr("pip_ui.ui.main_window.filedialog.askdirectory", lambda **kwargs: str(project))
    window.browse_workdir()
    assert window.settings.get("last_working_dir") == str(project)
    index = window.index_selector
    replies = iter(["Team", "https://packages.test/simple"])
    monkeypatch.setattr("pip_ui.ui.index_selector.simpledialog.askstring", lambda *a, **k: next(replies))
    index.add_custom()
    assert ("Team", "https://packages.test/simple") in index.custom_repos()
    window.tool_switcher.set_available("build", True)
    window.tool_switcher.select("build")
    assert "studio" in window._detect_project_status(window.active_plugin)
    window.tool_switcher.select("pip")
    window.on_command_select("install")
    window.on_requirements_change(str(project / "requirements.txt"))
    assert window.command_form is not None
    assert str(project / "requirements.txt") in window.command_form.get_argv()


def test_cancel_and_failed_run_feedback(workspace: MainWindow, monkeypatch: pytest.MonkeyPatch) -> None:
    window = workspace
    monkeypatch.setattr(window.runner, "run", Mock())
    window.on_command_select("list")
    error = Mock()
    monkeypatch.setattr("pip_ui.ui.main_window.error_dialog", error)
    window.run_command(["list"], "List")
    error.assert_called_once()
    monkeypatch.setattr(window.runner, "is_running", lambda: True)
    cancel = Mock()
    monkeypatch.setattr(window.runner, "cancel", cancel)
    window.output_panel.request_cancel()
    cancel.assert_called_once_with(force=False)
    monkeypatch.setattr("pip_ui.ui.main_window.confirm_dialog", lambda *args: False)
    window.output_panel.request_kill()
    assert cancel.call_count == 1
    monkeypatch.setattr("pip_ui.ui.main_window.confirm_dialog", lambda *args: True)
    window.output_panel.request_kill()
    cancel.assert_called_with(force=True)
    window.done_queue.put(-9)
    window.poll_queues()
    assert "Force killed" in window.output_panel.snapshot()["stderr"]


def test_help_worker_finishes_after_close(workspace: MainWindow, monkeypatch: pytest.MonkeyPatch) -> None:
    # Instantiate an independent panel with a controlled background help request.
    panel = HelpPanel(workspace)
    finished = threading.Event()
    unblock = threading.Event()

    def lookup(argv: list[str], **kwargs: object) -> subprocess.CompletedProcess[str]:
        assert unblock.wait(5)
        finished.set()
        return subprocess.CompletedProcess(argv, 0, "offline command reference", "")

    monkeypatch.setattr("pip_ui.ui.help_panel.subprocess.run", lookup)
    # The workspace fixture suppresses help subprocesses for its main window.
    spec = workspace.active_plugin.command_specs["list"]
    POPULATE_HELP(panel, spec, workspace.current_interpreter)
    POPULATE_HELP(panel, spec, workspace.current_interpreter)
    assert len(panel._pending) == 1
    panel.destroy()
    unblock.set()
    assert finished.wait(5)
    deadline = time.monotonic() + 5
    while panel._results.empty() and time.monotonic() < deadline:
        time.sleep(0.01)
    key, output = panel._results.get_nowait()
    assert key[1] == "list" and output == "offline command reference"


def choose_tool(window: MainWindow, name: str, command: str) -> Any:
    window.tool_switcher.set_available(name, True)
    window.tool_switcher.select(name)
    window.on_command_select(command)
    assert window.command_form is not None
    assert window.command_form.spec is not None and window.command_form.spec.name == command
    return window.command_form


def wait_for_view(window: MainWindow, ready: Callable[[], object]) -> None:
    deadline = time.monotonic() + 5
    while not ready() and time.monotonic() < deadline:
        window.update()
        time.sleep(0.01)
    assert ready()


def test_switch_between_packaging_tool_forms(workspace: MainWindow, monkeypatch: pytest.MonkeyPatch) -> None:
    """Every wrapped form must preview, copy and submit its active tool's invocation."""
    for module in ("pipx_apps_panel", "devpi_panel", "hatch_env_panel"):
        monkeypatch.setattr(f"pip_ui.ui.{module}.resolve_executable", lambda name: None)
    monkeypatch.setattr("pip_ui.ui.pipx_python_picker.PipxPythonPicker.refresh", lambda self: None)
    runner = Mock()
    monkeypatch.setattr(workspace.runner, "run", runner)
    monkeypatch.setattr("pip_ui.ui.main_window.confirm_dialog", lambda *a: True)
    for tool, command in (
        ("pipx", "pipx_install"),
        ("hatch", "hatch_env_create"),
        ("devpi", "devpi_index_create"),
        ("virtualenv", "create"),
        ("pypiserver", "pypiserver_update"),
    ):
        panel = choose_tool(workspace, tool, command)
        workspace.show_secrets.set(False)
        workspace.on_show_secrets_toggle()
        workspace.copy_command()
        assert tool in workspace.clipboard_get() or "pypi-server" in workspace.clipboard_get()
        assert panel.get_argv() == panel.command_form.get_argv()
        assert panel.title_label.cget("text") == panel.spec.label
        assert panel.desc_label.cget("text") == panel.spec.description
        panel.do_run()
        assert workspace.running_context is not None and workspace.running_context.tool == tool
        workspace.on_run_done(1)
        assert workspace.running_context is None


def test_tool_tables_feed_selected_command(workspace: MainWindow, monkeypatch: pytest.MonkeyPatch) -> None:
    replies = {
        ("pipx", "list", "--json"): json.dumps(
            {"venvs": {"formatter": {"metadata": {"main_package": {"package_version": "2"}}}}}
        ),
        ("hatch", "env", "show", "--json"): json.dumps({"docs": {"type": "virtual", "python": "3.12"}}),
        ("devpi", "index", "-l"): "current index\n\nteam/staging\n",
        ("devpi", "use"): "https://index.test/team/staging\nmore details",
    }

    def respond(argv: list[str], **_kwargs: Any) -> subprocess.CompletedProcess[str]:
        return subprocess.CompletedProcess(argv, 0, replies[tuple(argv)], "")

    monkeypatch.setattr(subprocess, "run", respond)
    for module in ("pipx_apps_panel", "devpi_panel", "hatch_env_panel"):
        monkeypatch.setattr(f"pip_ui.ui.{module}.resolve_executable", lambda name: name)
    monkeypatch.setattr("pip_ui.ui.pipx_python_picker.PipxPythonPicker.refresh", lambda self: None)
    for tool, command, item in (
        ("pipx", "pipx_install", "formatter"),
        ("hatch", "hatch_env_create", "docs"),
        ("devpi", "devpi_index_create", "team/staging"),
    ):
        panel = choose_tool(workspace, tool, command)
        if tool == "hatch":
            panel.notify_run_done(0, command, [])
        wait_for_view(workspace, panel._tree.get_children)
        assert panel._tree.item(item, "values")[0] == item
        panel._tree.selection_set(item)
        workspace.update()
        assert item in panel.get_argv()
        if tool == "devpi":
            assert panel._status_var.get() == "https://index.test/team/staging"


def test_served_artifacts_in_packages_directory(workspace: MainWindow, tmp_path: Path) -> None:
    panel = choose_tool(workspace, "pypiserver", "pypiserver_update")
    filenames = ["demo_tool-1.4-py3-none-any.whl", "sample-2.3.tar.gz", "notes.txt"]
    for name in filenames:
        (tmp_path / name).touch()
    panel.set_packages_dir(str(tmp_path))
    panel.notify_run_done(0, "pypiserver_update", [])
    wait_for_view(workspace, lambda: len(panel._tree.get_children()) == 2)
    assert panel._tree.item(filenames[0], "values")[:2] == ("demo-tool", "1.4")
    assert panel._tree.item(filenames[1], "values")[:2] == ("sample", "2.3")


def test_form_presets_save_load_delete(workspace: MainWindow, monkeypatch: pytest.MonkeyPatch) -> None:
    workspace.on_command_select("install")
    form = workspace.command_form
    assert isinstance(form, CommandForm)
    monkeypatch.setattr("pip_ui.ui.command_form.simpledialog.askstring", lambda *args, **kwargs: "team")
    form.raw_extra_var.set("sample")
    form.save_preset()
    form.raw_extra_var.set("")
    for action in ("Load", "Delete"):
        form.load_preset()
        dialog = next(child for child in form.winfo_children() if isinstance(child, tk.Toplevel))
        choices = next(child for child in dialog.winfo_children() if isinstance(child, tk.Listbox))
        assert choices.get(0) == "team"
        choices.selection_set(0)
        actions = next(child for child in dialog.winfo_children() if isinstance(child, ttk.Frame))
        button = next(child for child in actions.winfo_children() if child.cget("text") == action)
        assert isinstance(button, ttk.Button)
        button.invoke()
        assert form.raw_extra_var.get() == "sample"
    assert not form.presets.names_for("install")
