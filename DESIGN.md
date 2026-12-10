# Design guidelines

These guidelines come from the Context Shot app icon and apply to everything the user sees: icons, the capture overlay, annotations and the settings window. When adding a platform, keep the same look and adapt only what the platform requires.

## The idea

The icon tells the product story in three parts. Keep them consistent wherever they appear:

| Element | Means | Look |
| --- | --- | --- |
| Viewfinder corners | **Capture**: selecting part of the screen | Four dark L-shaped corners with rounded ends |
| Hand-drawn loop | **Highlight**: "I circled this" | A red marker loop that slightly overlaps itself, like a quick pen stroke |
| Speech bubble | **Comment**: the context added to a capture | A light rounded bubble with a curved tail |

Avoid a solid filled red circle: it reads as a "record" button, and Context Shot does not record video.

## Color

### Brand

| Role | Color | Use |
| --- | --- | --- |
| Brand gradient | `#4BB0FF` → `#2B6EF2` → `#4E35D6` | App icon background, diagonal from top-left to bottom-right |
| Brand blue | `#2B6EF2` | Accent color in the app's own UI (buttons, selected states) |
| Paper | `#FFFFFF` → `#E4EAF7` | Light surfaces, such as the bubble and comment backgrounds |
| Ink | `#24305E` | Dark lines and text on light surfaces |
| Highlight red | `#FF5A4F` → `#F0342A` | The highlight loop; `#F0342A` as a flat color |

### Annotation colors

Users can highlight in red, green or blue (see [docs/PRD.md](docs/PRD.md)). Use the same values everywhere: in the picker, on screen and in the saved image.

| Color | Value | Source |
| --- | --- | --- |
| Red | `#F0342A` | Highlight red from the icon |
| Blue | `#2B6EF2` | Brand blue from the icon |
| Green | `#2FBF71` | Proposed; not part of the icon. Matches the red and blue in brightness |

Annotations must stay readable on any screenshot, including light and dark ones. Use solid strokes, and draw comment text on a paper-colored bubble rather than directly on the image.

## Shape and line

- **Rounded everything:** rounded corners on surfaces, round line caps and round joins on strokes. No sharp corners.
- **Highlights look hand-drawn:** the circle tool draws a loop with a slight overlap, not a perfect geometric ring. Rectangles are the same gesture: one stroke with soft corners and a slight wobble, running a little past its start.
- **Consistent stroke weight:** about 3% of the icon size in the icon (30 px at 1024 px). Annotation strokes should feel equally bold, thick enough to see at a glance.
- **Tool icons:** the annotation toolbar shows each tool as its shape outline. Tools that open a comment show a small "abc" inside the outline; the plain tools are the outline alone. They are template images, so they follow the toolbar's text color.
- **Soft depth:** surfaces get a soft drop shadow straight down. Avoid hard edges, bevels and heavy 3D effects.

## App icon

- **Source:** [docs/assets/app-icon.svg](docs/assets/app-icon.svg).
- **Tile:** drawn on the macOS rounded-square tile, with a soft top glow and a faint light rim, like Apple's own icons. Other platforms may need a different tile shape; keep the bubble, corners and loop the same.
- **Small sizes:** at 16 and 32 px, use the simplified version. It has a larger bubble and a thicker loop, and it drops the viewfinder corners, which turn to mush at that size.

## Menu bar and tray icon

- Monochrome, black on transparent, so the system can tint it for light and dark menu bars. On macOS, load it as a template image.
- 18 × 18 pt, vector (PDF on macOS), so it stays sharp on every display.
- **Two states:**
  - **Normal:** an outlined bubble with a ring inside.
  - **Active**, while the user is annotating a capture: the bubble is filled and the ring is cut out of it. Both states are exactly the same size, so the icon does not jump when it switches.

## Assets

| Asset | Location |
| --- | --- |
| App icon (SVG, used by the README) | `docs/assets/app-icon.svg` |
| macOS app icon | `src/context_shot/platforms/macos/resources/AppIcon.icns` |
| macOS menu bar icon, normal | `src/context_shot/platforms/macos/resources/MenuBarIconTemplate.pdf` |
| macOS menu bar icon, active | `src/context_shot/platforms/macos/resources/MenuBarIconActiveTemplate.pdf` |

Platform-specific assets live in that platform's `resources/` folder. A new platform exports its own icon formats there from the same drawings.
