"""Application entry point."""

from context_shot.platforms import get_platform


def main() -> None:
    get_platform().run()
