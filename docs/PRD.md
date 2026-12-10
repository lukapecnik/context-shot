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
2. The cursor becomes a crosshair, just like the native tool. The user drags to select a part of the screen. Pressing Escape cancels.
3. The selected area opens in annotation mode.
4. The user picks a shape (rectangle or circle) and a color, then draws a highlight around the part that matters.
5. The user adds a comment to the highlight.
6. The user confirms, and the capture, with its highlights and comment, is saved to the chosen folder (Desktop by default).

## Features

### 1. Area capture

- Crosshair selection that looks and feels like the native Shift+Command+4.
- Click and drag to select any rectangular area of the screen.
- Works on every connected display.
- Escape cancels at any point without saving anything.

### 2. Highlighting

- Two shapes: **rectangle** and **circle**.
- Three colors: **red**, **green** and **blue**. Custom colors are not supported.
- The shape and color can be switched quickly with a click or a single key, without opening any menus.
- The last used shape and color are remembered for the next capture.
- A highlight can be moved, resized or removed before confirming.
- More than one highlight can be added to a capture.

### 3. Comments

- After drawing a highlight, the user can immediately type a comment for it.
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
- **Capture shortcut:** record any key combination. The default is Shift+Command+4.
- **Replace native screenshot shortcut:** if the user keeps Shift+Command+4, the app explains clearly that the built-in macOS shortcut has to be turned off and helps them do it.
- **Launch at login:** on or off.

## Success criteria

- Going from shortcut to saved, commented capture takes under 10 seconds for a typical use.
- Selecting an area feels no different from the native tool.
- A new user can change the save folder, format and shortcut without help.
