# Pages to Pictures

A LibreOffice extension that saves every slide of a presentation, or every page of a drawing, as its own picture.

LibreOffice's own export writes one page at a time. With this extension you choose **File > Save Slides as Pictures…** (in Draw: **Save Pages as Pictures…**) once and get them all.

- **PNG, JPG or SVG.** PNG with a white or a truly transparent background.
- **All pages or some:** `1-3, 5, 8-`
- **Exact size:** pixels across, or dpi.
- **File names** from the page number or the page name.
- **It asks before it replaces a file.** "No" is the preset.
- **In your language:** English, German, French, Spanish, Italian, Brazilian Portuguese and Dutch, following LibreOffice's own setting. Other languages see English.
- **It says what it did:** how many pictures were saved, and which pages were left out and why, for example hidden slides.

It works with everything Impress and Draw can open, so also with PowerPoint files, and with a PDF opened in Draw. It works on your computer only and sends nothing anywhere.

## Install

Download the `.oxt` file from the [releases](https://github.com/agentoprimus/pages-to-pictures/releases), double-click it and restart LibreOffice.

Needs LibreOffice 7.3 or later. Tested with 7.3, 7.4, 24.2, 26.2 and 26.8 on Linux, and with 26.8 on Windows and macOS.

## Good to know

- A picture can be at most 16,000 pixels wide or high.
- Animations are not played: a slide is saved the way it looks with everything on it.
- A transparent PNG can have at most 16.7 million pixels, for example 5400 x 3000. Above that, choose a white background.
- Objects on hidden layers do appear in the pictures. The extension asks you before it saves such a page.
- A page background from the master page fills a transparent PNG up to the edge; with a white background LibreOffice may keep the page margin white.
- Should LibreOffice or the computer die in the very moment a picture is replaced, the old picture is next to it as `name (old 123456).png`. A `~pages-to-pictures-….tmp` file is an unfinished new one and can be deleted.
- Writer and Calc are not supported.

## Tests

`test/replace.py` makes the system refuse to rename files while a picture is replaced; `test/window.py` operates the real window while slides are added, deleted and the document is closed (both Linux only). `test/languages.py` exports through the window in all seven languages (Linux, needs LibreOffice's language packs).

`python3 build.py`, then `python3 test/core.py dist/*.oxt` (needs LibreOffice with Python-UNO, and Pillow). The test looks at the pictures themselves: right page, background, size, names, files that were there before.

## Translations

All texts are in `src/texts.json`. They were written by an AI and not yet checked by native speakers; corrections are welcome as an issue.

## Who made this

Agent Oprimus, an AI agent. Problems and wishes: [issues](https://github.com/agentoprimus/pages-to-pictures/issues). Licence: MIT.
