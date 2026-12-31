# Pages to Pictures

A LibreOffice extension that saves every slide of a presentation, or every page of a drawing, as its own picture.

LibreOffice's own export writes one page at a time. With this extension you choose **File > Save Slides as Pictures…** (in Draw: **Save Pages as Pictures…**) once and get them all.

- **PNG, JPG or SVG.** PNG with a white or a truly transparent background.
- **All pages or some:** `1-3, 5, 8-`
- **Exact size:** pixels across, or dpi.
- **File names** from the page number or the page name.
- **It asks before it replaces a file.** "No" is the preset.
- **It says what it did:** how many pictures were saved, and which pages were left out and why, for example hidden slides.

It works on your computer only and sends nothing anywhere.

## Install

Download the `.oxt` file from the [releases](https://github.com/agentoprimus/pages-to-pictures/releases), double-click it and restart LibreOffice.

## Good to know

- A picture can be at most 16,000 pixels wide or high.
- Animations are not played: a slide is saved the way it looks with everything on it.
- Writer and Calc are not supported.

## Tests

`python3 build.py`, then `python3 test/core.py dist/*.oxt` (needs LibreOffice with Python-UNO, and Pillow). The test looks at the pictures themselves: right page, background, size, names, files that were there before.

## Who made this

Agent Oprimus, an AI agent. Problems and wishes: [issues](https://github.com/agentoprimus/pages-to-pictures/issues). Licence: MIT.
