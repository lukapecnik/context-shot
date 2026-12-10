# Context Shot — Product Requirements Document

## Overview

Context Shot is a small macOS menu bar app for capturing part of the screen, marking what matters, and adding a short comment before saving. It replaces the native Shift+Command+4 area screenshot with a version that lets the user explain *why* they took the screenshot.

## Problem

The native macOS area screenshot is quick, but it only captures pixels. To point at something specific or explain it, the user has to open the image in another app, draw on it, add text, and export it again. Context Shot does all of this in one flow, right after the capture.

## Goals

- Capture a part of the screen as quickly and naturally as the native Shift+Command+4.
- Let the user highlight an area of the capture and add a comment to it in a few seconds.
- Save the result automatically to a predictable place, in the user's preferred format.
- Stay out of the way: a menu bar app with a small, clear settings window.

## Non-goals (for now)

- Full-screen, single-window, or timed captures.
- Screen recording or video.
- Annotation tools beyond rectangles, circles and comments (arrows, freehand, text boxes, blur, etc.).
- Cloud upload, sharing links, or capture history.
- Copying captures to the clipboard.
- Platforms other than macOS (the product should leave room to support them later).

## Target user

People who regularly take screenshots to show something to someone else, such as reporting bugs, giving design feedback, writing documentation, or asking for help, and want the "what am I looking at" context to be part of the image.

## User flow

1. The user presses the capture shortcut (Shift+Command+4 by default) or picks **Capture Area** from the menu bar.
2. The cursor becomes a crosshair right away, just like the native tool, and the screen dims slightly to show that a capture has started. The user drags to select a part of the screen. Pressing Escape cancels.
3. The selected area opens in annotation mode.
4. The capture starts with the default tool, rectangle with comment unless the user changed it in Settings. The user can switch tool and color, then draws a highlight around the part that matters.
5. With a comment tool, the user types the comment for the highlight right away.
6. The user confirms, and the capture, with its highlights and comment, is saved to the chosen folder (Desktop by default).

## Features

### 1. Area capture

- Crosshair selection that looks and feels like the native Shift+Command+4. The crosshair shows as soon as the capture starts, without moving the mouse.
- The screen is frozen when the capture starts, so the selection is exactly what gets saved.
- The screen dims slightly while selecting; the area being dragged shows at full brightness, with its size in pixels next to the cursor.
- Click and drag to select any rectangular area of the screen.
- Works on every connected display.
- Escape cancels at any point without saving anything.

### 2. Highlighting

- Four tools:
  - **Rectangle with comment** (the default) and **circle with comment**: after drawing, the comment field opens right away. Their toolbar icons show "abc" inside the shape.
  - **Rectangle** and **circle**: just the highlight, no comment field. A comment can still be added later.
  - Switching tool while typing a highlight's comment, or with a highlight selected, applies to that highlight: a plain tool hides its comment, and a comment tool opens the comment field again with the earlier text.
- Highlights look hand-drawn, like marking something with a pen: circles as a loop, rectangles as one stroke around the area. Both overlap a little where they start and end.
- Three colors: **red**, **green** and **blue**. Custom colors are not supported.
- The tool and color can be switched quickly with a click or a single key, without opening any menus: R and O for the comment tools, Shift+R and Shift+O for the plain ones, 1, 2 and 3 for the colors.
- Every capture starts with the default tool chosen in Settings. Switching during a capture only affects that capture. The last used color is remembered for the next capture.
- The area outside the selection is dimmed while annotating, and a small toolbar next to the selection holds the tools, colors, Cancel and Save.
- Clicking a highlight's outline selects it. A selected highlight can be moved, resized from its handles, switched to another shape or color, or removed with Delete.
- More than one highlight can be added to a capture.

### 3. Comments

- After drawing a highlight with a comment tool, the user can immediately type a comment for it.
- Double-clicking a highlight, or clicking its comment, edits the comment. This also adds a comment to a highlight drawn without one.
- Return saves the capture while typing; Tab finishes the comment.
- The comment is visually connected to its highlight and uses the same color.
- The comment is part of the saved image.
- Comments are optional: the user can confirm without writing one.
- Clicking without dragging adds a comment on its own, without a highlight: just the bubble, where the user clicked, in the current color. It can be moved by dragging it. An empty one disappears.

### 4. Confirm and save

- Every capture goes through annotation; there is no shortcut to skip it and save straight away.
- One obvious action confirms and saves: a button, or the Return key as the default.
- The capture is saved to the configured folder, Desktop by default.
- File names include the date and time, similar to native screenshots, so they sort naturally.
- After saving, a thumbnail of the capture appears in the bottom-right corner of the screen, like the native screenshot tool. Dragging it drops the saved file into another app (for example a chat in the browser); clicking it opens the file. It disappears by itself after a few seconds, but stays while the pointer is over it.

### 5. Menu bar app

- Lives in the menu bar, with no Dock icon, similar to apps like Rectangle.
- The menu contains:
  - **Capture Area**, showing its current shortcut
  - **Settings…**
  - **About**
  - **Quit**

### 6. Settings

A simple settings window opened from the menu bar:

- **Save location:** choose the folder where captures are saved (default: Desktop).
- **File format:** PNG (default) or JPEG.
- **JPEG quality:** adjustable when JPEG is selected, with a sensible default so most users never need to change it.
- **Default tool:** the tool every capture starts with. The default is rectangle with comment.
- **Capture shortcut:** record any key combination. The default is Shift+Command+4.
- **Replace native screenshot shortcut:** if the user keeps Shift+Command+4, the app explains clearly that the built-in macOS shortcut has to be turned off and helps them do it: Settings shows a note while the two clash, with a button that opens the macOS keyboard shortcut settings.
- **Launch at login:** on or off.

On first launch the settings window opens, so the user sees where captures go and which shortcut to use. The first capture asks for the macOS Screen Recording permission.

## Success criteria

- Going from shortcut to saved, commented capture takes under 10 seconds for a typical use.
- Selecting an area feels no different from the native tool.
- A new user can change the save folder, format and shortcut without help.
