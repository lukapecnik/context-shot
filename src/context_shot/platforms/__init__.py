"""Platform implementations, selected at runtime for the current OS."""

import sys

from context_shot.platforms.base import Platform


def get_platform() -> Platform:
    """Return the implementation for the operating system we are running on."""
    if sys.platform == "darwin":
        from context_shot.platforms.macos import MacOSPlatform

        return MacOSPlatform()
    raise NotImplementedError(f"Context Shot does not support {sys.platform} yet.")
