<p align="center">
  <img src="docs/assets/app-icon.svg" alt="Context Shot icon" width="80" height="80">
</p>

<h1 align="center">Context Shot</h1>

<p align="center">
  Capture part of the screen, highlight what matters and add a comment, all in one step.
</p>

---

Context Shot is a small menu bar app that replaces the macOS <kbd>Shift</kbd>+<kbd>Command</kbd>+<kbd>4</kbd> area screenshot. After you select an area, you can circle or box the important part and explain it, so the screenshot carries its own context when you share it.

> **Status:** early development. macOS comes first; the project is structured so that other operating systems can be added later.

## How it works

1. Press the capture shortcut (<kbd>Shift</kbd>+<kbd>Command</kbd>+<kbd>4</kbd> by default).
2. Drag the crosshair to select part of the screen.
3. Highlight what matters with a rectangle or circle in red, green or blue.
4. Add a comment to the highlight.
5. Press <kbd>Return</kbd>. The capture is saved to your Desktop.

## Settings

Open **Settings…** from the menu bar icon to change:

- where captures are saved
- the file format (PNG or JPEG) and the JPEG quality
- the capture shortcut
- whether the app starts at login

## Development

Requires macOS, Python 3.14 and [uv](https://docs.astral.sh/uv/).

```bash
uv sync                    # install dependencies
uv run context-shot        # run the app
uv run ruff check .        # lint
uv run ruff format .       # format
```

## Project layout

```
src/context_shot/
  core/             shared logic, the same on every OS
  platforms/
    base.py         what each platform must provide
    macos/          the macOS implementation and its icons
docs/PRD.md         product requirements
```

See [docs/PRD.md](docs/PRD.md) for the full product requirements.
