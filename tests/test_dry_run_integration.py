"""Integration tests for dry-run mode."""

from __future__ import annotations

import time

import pytest

from pip_ui.ui.main_window import MainWindow


@pytest.mark.integration
def test_main_window_dry_run_execution(monkeypatch: pytest.MonkeyPatch) -> None:
    """Verify that MainWindow in dry_run mode 'executes' a command by printing it."""
    pytest.importorskip("tkinter")

    # Mock tool detection to avoid background threads firing after destroy()
    monkeypatch.setattr(MainWindow, "_start_tool_detection", lambda self: None)
    # Mock version check too
    monkeypatch.setattr("pip_ui.ui.main_window.check_latest_version", lambda v, cb: None)

    # Create root but don't start mainloop
    app = MainWindow(dry_run=True, no_history=True)

    # Select a command (e.g., 'list')
    app.command_tree.on_select("list")

    # List autoruns on selection. Let the regular Tk poll finish its single run.
    deadline = time.monotonic() + 5
    while app.running_context is not None and time.monotonic() < deadline:
        app.update()
        time.sleep(0.01)

    output = app.output_panel.get_stdout_text()
    assert "Dry run:" in output
    assert "-m pip list" in output

    app.destroy()
