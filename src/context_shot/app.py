"""Application entry point."""

from context_shot.platforms import get_platform


def main() -> None:
    platform = get_platform()
    print(f"Hello from context-shot on {platform.name}!")
