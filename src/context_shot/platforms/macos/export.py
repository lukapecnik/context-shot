"""Rendering the annotated capture and writing it to a PNG or JPEG file."""

from pathlib import Path
from typing import Any

from AppKit import NSGraphicsContext
from Foundation import NSURL
from Quartz import (
    CGBitmapContextCreate,
    CGBitmapContextCreateImage,
    CGColorSpaceCreateWithName,
    CGColorSpaceSupportsOutput,
    CGContextDrawImage,
    CGContextScaleCTM,
    CGContextTranslateCTM,
    CGImageCreateWithImageInRect,
    CGImageDestinationAddImage,
    CGImageDestinationCreateWithURL,
    CGImageDestinationFinalize,
    CGImageGetColorSpace,
    CGRectMake,
    kCGColorSpaceSRGB,
    kCGImageAlphaNoneSkipLast,
    kCGImageDestinationLossyCompressionQuality,
    kCGImagePropertyDPIHeight,
    kCGImagePropertyDPIWidth,
)

from context_shot.core.annotations import Highlight
from context_shot.core.geometry import Rect
from context_shot.core.settings import FileFormat
from context_shot.platforms.macos.drawing import draw_annotations

_UTI = {FileFormat.PNG: "public.png", FileFormat.JPEG: "public.jpeg"}


def render(
    display_image: Any, scale: float, selection: Rect, highlights: list[Highlight]
) -> Any:
    """Crop the display screenshot to selection and draw the highlights on it.

    selection is in points, relative to the display's top-left corner; the
    highlights are relative to the selection. Returns a CGImage at full pixel
    resolution.
    """
    px = Rect(
        round(selection.x * scale),
        round(selection.y * scale),
        round(selection.width * scale),
        round(selection.height * scale),
    )
    width, height = max(int(px.width), 1), max(int(px.height), 1)
    cropped = CGImageCreateWithImageInRect(
        display_image, CGRectMake(px.x, px.y, width, height)
    )

    color_space = CGImageGetColorSpace(display_image)
    if color_space is None or not CGColorSpaceSupportsOutput(color_space):
        color_space = CGColorSpaceCreateWithName(kCGColorSpaceSRGB)
    ctx = CGBitmapContextCreate(
        None, width, height, 8, 0, color_space, kCGImageAlphaNoneSkipLast
    )
    CGContextDrawImage(ctx, CGRectMake(0, 0, width, height), cropped)

    # Draw annotations in points with a top-left origin, like on screen.
    CGContextTranslateCTM(ctx, 0, height)
    CGContextScaleCTM(ctx, width / selection.width, -height / selection.height)
    ns_ctx = NSGraphicsContext.graphicsContextWithCGContext_flipped_(ctx, True)
    NSGraphicsContext.saveGraphicsState()
    NSGraphicsContext.setCurrentContext_(ns_ctx)
    try:
        bounds = Rect(0, 0, selection.width, selection.height)
        draw_annotations(highlights, bounds, shadow_scale=scale)
    finally:
        NSGraphicsContext.restoreGraphicsState()
    return CGBitmapContextCreateImage(ctx)


def write(
    image: Any, path: Path, file_format: FileFormat, jpeg_quality: int, scale: float
) -> None:
    """Write image to path. The DPI is set so a Retina capture opens at the size
    it had on screen, like macOS screenshots."""
    url = NSURL.fileURLWithPath_(str(path))
    dest = CGImageDestinationCreateWithURL(url, _UTI[file_format], 1, None)
    if dest is None:
        raise OSError(f"Cannot write to {path}")
    props = {
        kCGImagePropertyDPIWidth: 72 * scale,
        kCGImagePropertyDPIHeight: 72 * scale,
    }
    if file_format is FileFormat.JPEG:
        props[kCGImageDestinationLossyCompressionQuality] = jpeg_quality / 100
    CGImageDestinationAddImage(dest, image, props)
    if not CGImageDestinationFinalize(dest):
        raise OSError(f"Cannot write to {path}")
