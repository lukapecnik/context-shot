"""macOS implementation: menu bar app, capture overlay and global shortcut."""


class MacOSPlatform:
    name = "macOS"

    def run(self) -> None:
        from context_shot.platforms.macos.app import run

        run()
