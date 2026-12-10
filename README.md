<p align="center">
  <img src="docs/assets/app-icon.svg" alt="Context Shot icon" width="80" height="80">
</p>

<h1 align="center">Context Shot</h1>

<p align="center">
  Capture part of the screen, highlight what matters and add a comment, all in one step.
</p>

<p align="center">
  <a href="https://github.com/lukapecnik/context-shot/actions/workflows/ci.yml"><img src="https://github.com/lukapecnik/context-shot/actions/workflows/ci.yml/badge.svg?branch=main" alt="CI"></a>
  <a href="pyproject.toml"><img src="https://img.shields.io/python/required-version-toml?tomlFilePath=https%3A%2F%2Fraw.githubusercontent.com%2Flukapecnik%2Fcontext-shot%2Fmain%2Fpyproject.toml" alt="Python version"></a>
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
4. Type a comment for the highlight. Captures start with the rectangle-with-comment tool; pick another default in Settings.
5. Press <kbd>Return</kbd>. The capture is saved to your Desktop, and a thumbnail appears in the bottom-right corner: drag it into any app to drop the file there, or click it to open it.

macOS uses <kbd>Shift</kbd>+<kbd>Command</kbd>+<kbd>4</kbd> for its own screenshots, so turn that off in **System Settings → Keyboard → Keyboard Shortcuts → Screenshots**, or pick another shortcut. Settings shows a reminder while the two clash. The first capture asks for the **Screen Recording** permission.

### While annotating

| Key or action | Does |
| --- | --- |
| Drag inside the selection | Draw a highlight; with a comment tool, type its comment |
| Click without dragging | Add a comment on its own, without a highlight; drag its bubble to move it |
| <kbd>R</kbd> / <kbd>O</kbd> | Rectangle / circle with comment |
| <kbd>Shift</kbd>+<kbd>R</kbd> / <kbd>Shift</kbd>+<kbd>O</kbd> | Rectangle / circle without comment |
| <kbd>1</kbd> / <kbd>2</kbd> / <kbd>3</kbd> | Red / green / blue |
| Click a highlight's outline | Select it, to move it, resize it from its handles or change its shape and color |
| Double-click a highlight, or click its comment | Edit or add the comment |
| <kbd>Delete</kbd> | Remove the selected highlight |
| <kbd>Tab</kbd> | Finish typing a comment |
| <kbd>Return</kbd> | Save |
| <kbd>Esc</kbd> | Cancel without saving |

## Settings

Open **Settings…** from the app's menu bar or tray icon to change:

- where captures are saved
- the file format (PNG or JPEG) and the JPEG quality
- the default tool each capture starts with
- the capture shortcut
- whether the app starts at login

## Development

Requires Python 3.14 and [uv](https://docs.astral.sh/uv/). Running the app currently requires macOS.

```bash
uv sync                    # install dependencies
uv run context-shot        # run the app
uv run ruff check .        # lint
uv run ruff format .       # format
uv run pytest              # test
```

`main` is protected: every change goes through a pull request, and the [CI workflow](.github/workflows/ci.yml) (lint, format check and tests) must pass before it can be merged. CI also runs on every merge to `main`.

## Building the macOS app

```bash
packaging/macos/build.sh
```

This builds `dist/Context Shot.app` with PyInstaller, signs it and packs it into `dist/Context-Shot-<version>.dmg`. Open the DMG and drag **Context Shot** to **Applications** to install it.

The script signs with the first "Developer ID Application" or "Apple Development" certificate in your keychain. To pick one, copy `packaging/macos/build.env.example` to `packaging/macos/build.env` (not committed) and set `CODESIGN_IDENTITY` to a name or hash from `security find-identity -v -p codesigning`. Do this if you have more than one certificate, because macOS ties the Screen Recording permission to the certificate. Without a certificate it signs ad-hoc, and macOS then asks for the Screen Recording permission again after every build.

An app signed with an Apple Development certificate runs on your own Mac. To share it with others, sign it with a Developer ID certificate and notarize it, which needs a paid Apple Developer account.

## Project layout

```
src/context_shot/
  app.py            entry point, picks the platform for the current OS
  core/             shared logic, the same on every OS: settings, annotation
                    geometry, file names
  platforms/
    base.py         the platform API each platform implements
    macos/          the macOS implementation (PyObjC) and its icons:
                    app.py (menu bar app), overlay.py (selection and annotation),
                    drawing.py and export.py (rendering), thumbnail.py, hotkey.py,
                    settings_window.py
packaging/
  macos/            PyInstaller spec, entitlements and build script for the app and DMG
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
