# FileFlow

**Convert images and PDFs from the web, desktop, or Chrome toolbar.**

FileFlow is an independently developed file-conversion project built with **Python, FastAPI, PySide6, HTML, CSS, and JavaScript**. It combines everyday image conversion with batch processing, PDF tools, adjustable image quality, and format recommendations in one project.

**[Open the FileFlow website](https://fileflow-k3e6.onrender.com/)** · **[Windows preview downloads](https://github.com/Burcu-weining/FileFlow/releases)** · **[Source code](https://github.com/Burcu-weining/FileFlow)**

> **Project status:** Active development. The live website may run an earlier deployment until the latest code is merged and deployed. HEIC/AVIF support also depends on the codecs available in the running environment. Please use non-sensitive test files while the public upload service is being evaluated.

## What FileFlow can do

### Image conversion and optimization

- Convert between **JPG/JPEG, PNG, and WEBP**, and convert supported images into **PDF**.
- Export **AVIF** images using an environment with AVIF encoding support; HEIC/HEIF images are supported as *inputs* when `pillow-heif` is installed.
- Adjust **JPG, WEBP, and AVIF** output quality (20–95).
- Optionally request a **target file size** for lossy image formats. The target is best-effort, **not guaranteed**.
- Use **Smart Convert** to recommend an output format for smaller size, preserved decoded-pixel quality, transparency, or document sharing.
- Compare original and converted image previews, and view file-size information in the web interface.

### Batch conversion (web application)

- Select **up to five images** and convert them in one operation.
- Download the outputs together in a **ZIP archive**.
- Server-side batch limits are **10 MiB per file** and **20 MiB total**.
- Batch conversion supports image inputs, not PDF inputs.

### PDF conversion and tools (web application)

- Convert a **single-page PDF** to PNG or JPG.
- Convert a **multi-page PDF** into a ZIP of page images (up to 20 pages for the original PDF-to-image converter).
- **Merge** 2–5 PDFs (up to 40 pages combined).
- **Split** a PDF into individual PDFs, packaged as a ZIP (up to 20 pages).
- **Extract** selected pages into a new PDF, using selections such as `1,3-5`.
- **Rotate** PDF pages by 90°, 180°, or 270°.
- Password-protected PDFs are not supported.

## Available interfaces

| Platform | What it offers | Status |
|---|---|---|
| **Website** | Single-file conversion, previews, batch conversion, image optimization, Smart Convert, PDF tools | Public demo; latest upgrades require deployment |
| **macOS desktop** | PySide6 interface, drag-and-drop, multi-file queue, progress tracking, local conversion | Built and tested locally |
| **Windows desktop** | Packaged executable with automated startup and conversion smoke tests | [Preview release](https://github.com/Burcu-weining/FileFlow/releases); interactive Windows testing pending |
| **Chrome extension** | Single-file conversion, preview, download, quality controls, Smart Convert recommendations | Manual installation from this repository; not in the Chrome Web Store |

The desktop interface uses the original image/PDF conversion engine; the advanced batch and PDF toolkit are currently features of the web interface.

## Supported file formats

| Input | Output / operation |
|---|---|
| JPG / JPEG, PNG, WEBP | JPG, PNG, WEBP, PDF; AVIF when supported |
| HEIC / HEIF | JPG, PNG, WEBP, PDF; AVIF when supported |
| AVIF | JPG, PNG, WEBP, PDF; AVIF when supported |
| PDF | JPG or PNG page images; merge, split, extract, rotate in PDF Tools |

**Notes:** HEIC/HEIF is currently an input format, not an output format. AVIF requires compatible Pillow codecs. JPG and PDF do not preserve transparency; transparent image pixels are composited onto white when converting to those formats. SVG, DOCX, PPTX, video, and audio conversion are not currently included.

## Screenshots

### Web application

![FileFlow web interface](screenshots/web.png)

### Desktop application

![FileFlow desktop interface](screenshots/desktop.png)

## Use the web application

Visit **[FileFlow](https://fileflow-k3e6.onrender.com/)**.

1. Choose **Convert**, **Batch**, or **PDF Tools**.
2. Select the file(s) and the desired output or operation.
3. For image conversion, optionally set image quality, a target file size, or a Smart Convert goal.
4. Run the conversion, inspect the result when preview is available, and download the output.

The service uses Render's free tier, so the first request after inactivity can be slower while the server starts. File size, rate, processing-time, and resource limits apply.

## Install the Chrome extension (free, manually)

The extension uses **Chrome Manifest V3** and communicates with the FileFlow API over HTTPS. It does **not** require the Chrome Web Store or a paid account for manual installation.

1. Open the [FileFlow repository](https://github.com/Burcu-weining/FileFlow).
2. Select **Code → Download ZIP** and unzip the repository.
3. Open Google Chrome and navigate to `chrome://extensions`.
4. Enable **Developer mode** in the upper-right corner.
5. Click **Load unpacked** and select the **`extension`** folder containing `manifest.json`.
6. Use Chrome's puzzle-piece Extensions menu to **pin FileFlow** to the toolbar.
7. Click the FileFlow icon, select a supported file, choose an output format, and press **Convert file**.
8. Preview and download the result **before closing the popup**; closing it clears its temporary state.

**Extension scope:** Single-file conversion, image-quality adjustment, Smart Convert recommendations, and download. For **batch conversion and PDF merge/split/extract/rotate**, open the full website using the link in the popup.

**Privacy note:** Files selected in the extension are uploaded to `https://fileflow-k3e6.onrender.com/convert` or the appropriate advanced API endpoint. Avoid confidential or sensitive files while the service is in active development. The extension requests host access only to the FileFlow Render domain.

To reload after changing extension source code, visit `chrome://extensions` and click **Reload** on the FileFlow card.

## Run FileFlow locally

**Requirements:** Python 3.12 recommended and Git.

```bash
git clone https://github.com/Burcu-weining/FileFlow.git
cd FileFlow
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
python -m uvicorn api.server:app --reload
```

Open `http://127.0.0.1:8000/` or `http://127.0.0.1:8000/web/`. Interactive API documentation is at `http://127.0.0.1:8000/docs`.

On Windows, activate the environment with `.venv\Scripts\activate` instead.

### Run the desktop interface

```bash
python -m pip install PySide6
python -m app.interface
```

The packaged Windows preview is also available under [GitHub Releases](https://github.com/Burcu-weining/FileFlow/releases). Extract the complete ZIP and keep `FileFlow.exe` beside its `_internal` directory. No separate Python installation is needed to run the packaged executable on Windows.

## API endpoints

| Endpoint | Purpose |
|---|---|
| `GET /` | Redirect to the website |
| `GET /health` | Health check |
| `POST /convert` | Original image/PDF conversion |
| `POST /convert-advanced` | Single-image conversion with quality and optional target size |
| `POST /convert-batch` | Batch image conversion to ZIP |
| `POST /pdf-tools` | Merge, split, extract, or rotate PDFs |
| `GET /recommend` | Explainable output-format suggestion |

## Architecture and technologies

```text
Browser / Chrome extension         Desktop app (PySide6)
          |                                  |
          v                                  v
   FastAPI endpoints                Original local converter
          |
   Bounded worker subprocesses
          |
   +------+------------------+
   |                         |
Image engine (Pillow)       PDF engine (PyMuPDF)
   |                         |
HEIC (pillow-heif)          PDF tools / page export
   |                         |
   +----------+--------------+
              |
       Images / PDFs / ZIPs
```

**Stack:** Python, FastAPI, Uvicorn, Pillow, optional HEIC/AVIF codecs, PyMuPDF, PySide6, HTML, CSS, JavaScript, Chrome Manifest V3, pytest, PyInstaller, GitHub Actions, and Render.

## Reliability and limits

The project includes validation for supported formats and file sizes, image pixel-count limits, PDF page-count limits, temporary-file cleanup, output-size checks, basic concurrency limiting, rate limiting, conversion timeouts, and Linux subprocess resource limits.

The standard hosted endpoint has a **10 MiB upload limit**, and converted downloads are limited to **50 MiB**. Advanced batch/PDF tools have additional count and combined-size limits. These safeguards reduce common resource problems but are **not a complete security audit** or guarantee against malicious documents.

## Testing

The repository contains automated tests for image/PDF conversion, error handling, file-size limits, cleanup, rate limiting, and timeouts, plus Windows packaged-app smoke tests in GitHub Actions.

```bash
python -m pip install pytest httpx PySide6
python -m pytest tests/ -v
```

Automated tests of the Windows executable have covered GUI initialization and representative JPG, PNG, PDF, and ZIP conversions. **Interactive Windows GUI behavior is not yet fully verified.** Run the full local test suite and check advanced features before deploying new changes to Render.

## Project structure

```text
FileFlow/
├── .github/workflows/       # Windows build and automated smoke tests
├── api/                     # FastAPI routes, subprocess workers, resource controls
├── app/                     # Conversion engine, PDF tools, desktop interface
├── assets/                  # Application icons
├── extension/               # Chrome Manifest V3 popup
│   ├── manifest.json
│   ├── popup.html
│   ├── popup.css
│   └── popup.js
├── screenshots/             # README screenshots
├── tests/                   # Automated tests
├── web/                     # Website HTML/CSS/JavaScript
├── launcher.py              # Desktop entry point and smoke tests
├── requirements.txt
├── Dockerfile
└── README.md
```

## Future improvements

- Finish broader security, memory, and deployment tests for the advanced operations.
- Add SVG support after reviewing safe SVG processing.
- Add batch processing and PDF tools to the Chrome extension.
- Add a browser right-click conversion feature.
- Expand automated browser and Windows GUI testing.
- Consider Chrome Web Store publication.

## Development status

**FileFlow is an actively developed portfolio project.** The web application is public, the Windows download is labeled as a preview, and the Chrome extension can be installed manually from the repository. New features are available in the source code but should be tested and deployed before being advertised as available on the live service.
