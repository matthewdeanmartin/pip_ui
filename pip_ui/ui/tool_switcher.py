"""Tool chooser displayed above the interpreter picker."""

from __future__ import annotations

import tkinter as tk
from collections.abc import Callable
from tkinter import ttk
from typing import Any

from pip_ui.tools import ToolPlugin, get_plugin, get_registry
from pip_ui.ui.dialogs import info_dialog


class ToolSwitcher(ttk.Frame):
    """Choose a packaging tool or show its installation hint."""

    def __init__(
        self,
        parent: tk.Misc,
        on_switch: Callable[[ToolPlugin], None],
        **kwargs: Any,
    ) -> None:
        super().__init__(parent, **kwargs)
        self.on_switch = on_switch
        self.plugins = tuple(get_registry())
        self._available = {p.name: p.name == "pip" for p in self.plugins}
        self._active_name = "pip"
        self.configure(style="Workspace.TFrame", padding=(14, 8))
        ttk.Label(self, text="Packaging workspace", style="Workspace.TLabel").pack(side=tk.LEFT)
        self.picker = ttk.Combobox(self, state="readonly", width=24)
        self.picker.pack(side=tk.RIGHT)
        ttk.Label(self, text="Tool", style="WorkspaceField.TLabel").pack(side=tk.RIGHT, padx=(12, 6))
        self.picker.bind("<<ComboboxSelected>>", self._choose)
        self._refresh_states()

    def _choose(self, _event: tk.Event) -> None:
        index = self.picker.current()
        if index >= 0:
            self._on_click(self.plugins[index])

    def _on_click(self, plugin: ToolPlugin) -> None:
        if not self._available.get(plugin.name, False):
            self._refresh_states()
            extra = plugin.extra or plugin.name
            info_dialog(
                self,
                f"{plugin.label} not found",
                f"{plugin.label} is not installed or not detectable.\n\n"
                f"Install it with:\n\n    pip install pip-ui-tkinter[{extra}]\n\n"
                f"Then restart pip-ui.",
            )
            return
        self._active_name = plugin.name
        self._refresh_states()
        self.on_switch(plugin)

    def set_available(self, plugin_name: str, available: bool) -> None:
        """Update availability state for a plugin (call via after() from background thread)."""
        self._available[plugin_name] = available
        self._refresh_states()

    def select(self, plugin_name: str) -> None:
        """Programmatically select a tool tab (restores from settings on startup)."""
        plugin = get_plugin(plugin_name)
        if plugin is not None and self._available.get(plugin_name, False):
            self._active_name = plugin_name
            self._refresh_states()
            self.on_switch(plugin)

    def _refresh_states(self) -> None:
        self.picker.configure(
            values=[p.label if self._available[p.name] else f"{p.label} (unavailable)" for p in self.plugins]
        )
        self.picker.current(next(i for i, p in enumerate(self.plugins) if p.name == self._active_name))

    @staticmethod
    def configure_styles(root: tk.Tk) -> None:
        """Set the desktop workspace colors and control spacing."""
        style = ttk.Style(root)
        style.theme_use("clam")
        style.configure(".", background="#f2f4f8", foreground="#23324a")
        style.configure("Workspace.TFrame", background="#222d48")
        style.configure("Workspace.TLabel", background="#222d48", foreground="white", font=("Segoe UI", 15, "bold"))
        style.configure("WorkspaceField.TLabel", background="#222d48", foreground="#d5dfef")
        style.configure("TButton", padding=(8, 4), background="white", relief="flat", bordercolor="#c2cad8")
        style.configure("Run.TButton", background="#364f93", foreground="white")
        style.map(
            "Run.TButton",
            background=[("active", "#253f83"), ("disabled", "#dae0ec")],
            foreground=[("disabled", "#495871")],
        )
        style.configure("Treeview", rowheight=25, fieldbackground="white", background="white")
        style.map("Treeview", background=[("selected", "#365994")], foreground=[("selected", "white")])
