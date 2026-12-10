<p align="center">
  <img src="docs/assets/app-icon.svg" alt="Context Shot icon" width="80" height="80">
</p>

<h1 align="center">Context Shot</h1>

<p align="center">
  Capture part of the screen, highlight what matters and add a comment, all in one step.
</p>

---

Context Shot is a small desktop app for area screenshots. After you select part of the screen, you can circle or box the important part and explain it, so the screenshot carries its own context when you share it.

## Platform support

| Platform | Status |
| --- | --- |
| macOS | In development |
| Windows, Linux | Not yet implemented |

Context Shot is currently implemented for macOS only. The app is split into shared logic and a platform layer, so other operating systems can be supported by implementing the platform API (see [Adding a platform](#adding-a-platform)).

## How it works

1. Press the capture shortcut. On macOS it defaults to <kbd>Shift</kbd>+<kbd>Command</kbd>+<kbd>4</kbd>, replacing the built-in area screenshot.
2. Drag the crosshair to select part of the screen.
3. Highlight what matters with a rectangle or circle in red, green or blue.
4. Add a comment to the highlight.
5. Press <kbd>Return</kbd>. The capture is saved to your Desktop.

## Settings

Open **Settings…** from the app's menu bar or tray icon to change:

- where captures are saved
- the file format (PNG or JPEG) and the JPEG quality
- the capture shortcut
- whether the app starts at login

## Development

Requires Python 3.14 and [uv](https://docs.astral.sh/uv/). Running the app currently requires macOS.

```bash
uv sync                    # install dependencies
uv run context-shot        # run the app
uv run ruff check .        # lint
uv run ruff format .       # format
```

## Project layout

```
src/context_shot/
  app.py            entry point, picks the platform for the current OS
  core/             shared logic, the same on every OS
  platforms/
    base.py         the platform API each platform implements
    macos/          the macOS implementation and its icons
docs/PRD.md         product requirements
```

## Adding a platform

1. Create a package under `src/context_shot/platforms/`, for example `windows/`.
2. Implement the `Platform` interface from [`platforms/base.py`](src/context_shot/platforms/base.py) there.
3. Register it in `get_platform()` in [`platforms/__init__.py`](src/context_shot/platforms/__init__.py) for the matching OS.

Shared behavior belongs in `core/`, so each platform only provides what is specific to its OS. The platform API is still small and will grow as features are built.

See [docs/PRD.md](docs/PRD.md) for the full product requirements.

## License

[MIT](LICENSE)
