# pip-ui-tkinter

A Tkinter desktop GUI that puts a friendly face on Python's most-used packaging tools. Instead of remembering flags across `pip`, `pipx`, `build`, `twine`, `virtualenv`, `pip-audit`, `hatch`, `flit`, `pypi-server`, `devpi`, `poetry`, `pipenv`, `uv`, and `deptry`, you click through them in a single window — with discoverable forms, live output, and guardrails on the destructive bits.

![Packaging workspace showing a local project's Python interpreter, the pip list command preview, and the installed packages returned by that command.](https://raw.githubusercontent.com/matthewdeanmartin/pip_ui/main/docs/images/packaging-workspace.png)

Choose a packaging tool from the **Tool** dropdown and select a command on the left.
The preview includes the selected interpreter and applicable index or pipx Python override.
**More** contains presets, the full argument list and **Copy as Python**. Open **Command help** for the reference pane.

## Why pip-ui-tkinter

- **One window, fourteen tools.** Switch between `pip`, `pipx`, `build`, `twine`, `virtualenv`, `pip-audit`, `hatch`, `flit`, `pypi-server`, `devpi`, `poetry`, `pipenv`, `uv`, and `deptry` from a single tool switcher. No need to context-switch between docs, terminals, and tutorials.
- **Discoverable commands.** Every subcommand and flag is laid out as a tree with a generated form. You see what's available without `--help`-ing your way through ten layers of subcommands.
- **Real CLI underneath.** The UI doesn't reimplement anything — it constructs the exact CLI invocation and runs it. The full argv is shown before and after every run, so you can copy/paste it into a script or learn what the UI just did.
- **Safety rails.** Commands are classified as read-only, environment-modifying, destructive, or risky-config. A `--safe-mode` flag prompts for confirmation before anything that would uninstall, purge, or rewrite configuration. Global installs are flagged. Secrets in flags are redacted in history and output.
- **Pure Python, pure stdlib UI.** Tkinter ships with Python — no Electron, no browser, no npm. The app launches fast and runs anywhere Python and Tk do.

## Features

### Multi-tool support

Each tool is a plugin with its own command catalog, run mode, and (where relevant) custom panel:

| Tool | What it does in pip-ui |
|---------------|--------------------------------------------------------------|
| `pip` | Install, uninstall, list, freeze, show, check, inspect, configure, cache, debug |
| `pipx` | Install and manage CLI apps in isolated envs; pick the Python they use |
| `build` | Build sdists and wheels for the current project |
| `virtualenv` | Create virtual environments with a guided form |
| `twine` | Upload, check, and register distributions |
| `pip-audit` | Scan an env or requirements file; results render in a dedicated panel |
| `hatch` | Project and environment commands with an environment panel |
| `flit` | Build and publish flit-managed projects |
| `pypi-server` | Run a local PyPI-compatible index for testing |
| `devpi` | Drive a devpi server and client from a dedicated panel |
| `poetry` | Add/remove/update dependencies, manage envs, build and publish via poetry |
| `pipenv` | Install/uninstall packages, manage Pipfile lockfile, audit, run scripts |
| `uv` | Fast dependency management, venv creation, Python installs, build, publish, cache |
| `deptry` | Scan for missing, unused, transitive, and misplaced dependencies |

### Interpreter & environment awareness

- Auto-discovers the system Python, the active `VIRTUAL_ENV`, project `.venv`, and `python`/`py` on `PATH`.
- Switch interpreters per-run from the dropdown; the UI invokes commands via `python -m <tool>` against the selected interpreter so you can target any env.
- Working-directory picker — point any command at a specific project.
- `--diagnostics` mode prints a Markdown report on the selected interpreter without launching the GUI.

### Forms generated from command specs

- Every command knows its required and optional arguments, types, choices, and help text. The form is rendered from that spec, so you get the right widget (checkbox, picker, multi-value, text) for the right flag.
- Per-command global options dialog (proxy, index URL, trusted hosts, etc.) so you don't repeat yourself.
- Requirements-file picker, index selector, and certificate tester live alongside the form.

The command preview and Copy Command use Bash quoting, including in Git Bash on Windows. More → Copy as Python gives you the same argument list as runnable Python.

### Live output and history

- Stdout/stderr stream into an output panel as the command runs — no waiting for completion to see what happened.
- Results and command help are cached in memory and disappear when the window closes. Up to 16 recent result snapshots of at most 256 Ki characters each can be restored for the same tool, interpreter, project and command arguments. Larger output stays in the current view and can be saved explicitly. The PyPI update check discards the response after reading the latest version.
- Command history saves the redacted invocation, working directory, exit code and duration under `~/.pip_ui/history.jsonl`. Use `--no-history` to disable it. Settings and named presets also live under `~/.pip_ui`. Each packaging tool manages its own download cache.
- Common pip errors are intercepted and translated to a plain-language explanation.

### Safety and secrets

- `--safe-mode` puts a confirmation dialog in front of any destructive or config-mutating command.
- Auto-detection of global installs warns before they're committed.
- Tool plugins declare which flags carry secrets (tokens, passwords); those values are redacted in the output panel and history file.

### Self-update check

- The app checks for newer versions of `pip-ui-tkinter` in the background and surfaces an upgrade hint when one's available. Manual checks available from the menu.

## Installation

```bash
pipx install pip-ui-tkinter
pip-ui
```

### Run from a git clone, without installing

This needs only Python and tkinter: no pip, no virtual environment and no access to PyPI.

```bash
git clone https://github.com/matthewdeanmartin/pip_ui.git
cd pip_ui
python -m pip_ui
```

No git? Use **Code > Download ZIP** on GitHub, unzip it, and run the last command in that folder.

The app itself needs no packages. Running a command needs that tool in the Python you select.

### Optional extras

Extras are never installed unless you name them. Each one installs a tool for pip-ui to drive:

```bash
pipx install "pip-ui-tkinter[twine]"
pipx install "pip-ui-tkinter[all-tools]"
```

The extras are `build`, `virtualenv`, `twine`, `pip-audit`, `hatch`, `flit`, `pipx`, `pypiserver`, `devpi`, `poetry`,
`pipenv`, `uv` and `deptry`. `all-tools` and `all` both install everything.

## Command-line flags

```bash
pip-ui --interpreter /path/to/python   # start with a specific interpreter selected
pip-ui --working-directory ./myproj    # start in a specific project dir
pip-ui --safe-mode                     # confirm before destructive commands
pip-ui --no-history                    # do not record history to disk
pip-ui --diagnostics                   # print env diagnostics and exit
```

## Requirements

- Python 3.11+
- Tkinter (bundled with python.org installers; on Linux install your distro's `python3-tk` package)


## Links

- Source: <https://github.com/matthewdeanmartin/pip_ui>
- Issues: <https://github.com/matthewdeanmartin/pip_ui/issues>
- Changelog: [CHANGELOG.md](https://github.com/matthewdeanmartin/pip_ui/blob/main/CHANGELOG.md)

## License

MIT — see [LICENSE](https://github.com/matthewdeanmartin/pip_ui/blob/main/LICENSE).

## Project Links

- [Homepage](https://matthewdeanmartin.github.io/pip_ui/)
- [GitHub](https://github.com/matthewdeanmartin/pip_ui)
- [PyPI](https://pypi.org/project/pip-ui-tkinter/)
- [Documentation](https://pip-ui.readthedocs.io/en/latest/)
- [Bug Tracker](https://github.com/matthewdeanmartin/pip_ui/issues)
- [Change Log](https://github.com/matthewdeanmartin/pip_ui/blob/main/CHANGELOG.md)
