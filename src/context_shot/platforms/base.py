"""Interface every platform implementation provides."""

from typing import Protocol


class Platform(Protocol):
    """A platform-specific implementation of Context Shot."""

    name: str

    def run(self) -> None:
        """Start the app and block until it quits."""
        ...
