"""Interface every platform implementation provides."""

from typing import Protocol


class Platform(Protocol):
    """A platform-specific implementation of Context Shot."""

    name: str
