"""Taking screenshots of every display with ScreenCaptureKit."""

import os
from collections.abc import Callable
from dataclasses import dataclass
from typing import Any

from AppKit import NSScreen
from PyObjCTools import AppHelper
from ScreenCaptureKit import (
    SCContentFilter,
    SCScreenshotManager,
    SCShareableContent,
    SCStreamConfiguration,
)


@dataclass
class DisplayShot:
    """A screenshot of one display, taken when the capture shortcut was pressed."""

    screen: Any  # NSScreen
    image: Any  # CGImage, in pixels
    scale: float  # pixels per point


def screen_id(screen: Any) -> int:
    return int(screen.deviceDescription()["NSScreenNumber"])


def capture_displays(on_done: Callable[[list[DisplayShot], Any], None]) -> None:
    """Capture every display without this app's windows.

    Calls on_done(shots, error) on the main thread. error is the first NSError,
    or None; shots has the displays that worked.
    """

    def got_content(content: Any, error: Any) -> None:
        if error is not None or content is None:
            AppHelper.callAfter(on_done, [], error)
        else:
            AppHelper.callAfter(_capture_all, content, on_done)

    SCShareableContent.getShareableContentExcludingDesktopWindows_onScreenWindowsOnly_completionHandler_(  # noqa: E501
        False, True, got_content
    )


def _capture_all(content: Any, on_done: Callable[[list[DisplayShot], Any], None]):
    screens = {screen_id(s): s for s in NSScreen.screens()}
    pid = os.getpid()
    own_apps = [a for a in content.applications() if a.processID() == pid]
    jobs = [(d, screens.get(d.displayID())) for d in content.displays()]
    jobs = [(d, s) for d, s in jobs if s is not None]
    if not jobs:
        on_done([], None)
        return

    shots: list[DisplayShot] = []
    errors: list[Any] = []
    remaining = [len(jobs)]

    def finish_one() -> None:
        remaining[0] -= 1
        if remaining[0] == 0:
            on_done(shots, errors[0] if errors else None)

    for display, screen in jobs:
        scale = float(screen.backingScaleFactor())
        size = screen.frame().size
        config = SCStreamConfiguration.alloc().init()
        config.setWidth_(round(size.width * scale))
        config.setHeight_(round(size.height * scale))
        config.setShowsCursor_(False)
        content_filter = SCContentFilter.alloc()
        content_filter = (
            content_filter.initWithDisplay_excludingApplications_exceptingWindows_(
                display, own_apps, []
            )
        )

        def got_image(image, error, screen=screen, scale=scale):
            def on_main():
                if image is not None:
                    shots.append(DisplayShot(screen, image, scale))
                elif error is not None:
                    errors.append(error)
                finish_one()

            AppHelper.callAfter(on_main)

        SCScreenshotManager.captureImageWithFilter_configuration_completionHandler_(
            content_filter, config, got_image
        )
