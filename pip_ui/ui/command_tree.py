"""Command tree panel with search and grouping."""

from __future__ import annotations

import tkinter as tk
from collections.abc import Callable
from tkinter import ttk
from typing import Any

from pip_ui.command_specs import COMMAND_GROUPS, get_commands_by_group
from pip_ui.models import CommandSpec


class CommandTree(ttk.Frame):
    def __init__(self, parent: tk.Widget, on_select: Callable[[str], None], **kwargs: Any) -> None:
        super().__init__(parent, **kwargs)
        self.on_select = on_select
        self.group_ids: dict[str, str] = {}
        self.item_to_command: dict[str, str] = {}
        # Active specs/groups — defaults to pip, replaced on tool switch.
        self._active_specs: dict[str, CommandSpec] | None = None
        self._active_groups: list[str] | None = None
        self.build_ui()

    def build_ui(self) -> None:
        search_frame = ttk.Frame(self)
        search_frame.pack(side=tk.TOP, fill=tk.X, padx=4, pady=4)
        ttk.Label(search_frame, text="Search:").pack(side=tk.LEFT)
        self.search_var = tk.StringVar()
        self.search_var.trace_add("write", lambda *a: self.filter_commands())
        self.search_entry = ttk.Entry(search_frame, textvariable=self.search_var)
        self.search_entry.pack(side=tk.LEFT, fill=tk.X, expand=True, padx=(4, 0))

        scrollbar = ttk.Scrollbar(self)
        scrollbar.pack(side=tk.RIGHT, fill=tk.Y)

        self.tree = ttk.Treeview(
            self,
            yscrollcommand=scrollbar.set,
            selectmode="browse",
            show="tree",
        )
        self.tree.pack(fill=tk.BOTH, expand=True, padx=4, pady=4)
        scrollbar.config(command=self.tree.yview)
        self.tree.bind("<<TreeviewSelect>>", self.on_tree_select)

        self.populate_tree()

    def load_plugin(self, command_specs: dict[str, CommandSpec], command_groups: list[str]) -> None:
        """Replace the tree contents with the given tool's commands."""
        self._active_specs = command_specs
        self._active_groups = command_groups
        self.search_var.set("")
        self.populate_tree()

    def populate_tree(self, filter_text: str = "") -> None:
        for item in self.tree.get_children():
            self.tree.delete(item)
        self.group_ids = {}
        self.item_to_command = {}

        if self._active_specs is not None and self._active_groups is not None:
            specs_by_group: dict[str, list[CommandSpec]] = {g: [] for g in self._active_groups}
            for spec in self._active_specs.values():
                if spec.group in specs_by_group:
                    specs_by_group[spec.group].append(spec)
                else:
                    specs_by_group[spec.group] = [spec]
            groups = self._active_groups
        else:
            specs_by_group = get_commands_by_group()
            groups = COMMAND_GROUPS

        ft = filter_text.lower().strip()

        for group in groups:
            specs = specs_by_group.get(group, [])
            matching = [
                s
                for s in specs
                if not ft or ft in s.name.lower() or ft in s.label.lower() or ft in s.description.lower()
            ]
            if not matching:
                continue
            group_id = self.tree.insert("", tk.END, text=group, open=True)
            self.group_ids[group] = group_id
            for spec in matching:
                item_id = self.tree.insert(group_id, tk.END, text=spec.label)
                self.item_to_command[item_id] = spec.name

    def filter_commands(self) -> None:
        self.populate_tree(self.search_var.get())

    def on_tree_select(self, _event: Any) -> None:
        selection = self.tree.selection()
        if not selection:
            return
        item_id = selection[0]
        command_name = self.item_to_command.get(item_id)
        if command_name:
            self.on_select(command_name)

    def focus_search(self) -> None:
        self.search_var.set("")
        self.search_entry.focus_set()
