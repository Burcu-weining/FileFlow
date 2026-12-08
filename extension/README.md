# FileFlow — Chrome Extension

**A lightweight Chrome extension for converting images and PDFs directly from your browser toolbar.**

FileFlow is a Chrome Manifest V3 extension that connects to the existing FileFlow API. It allows users to select, convert, preview, and download files without opening a separate website.

🌐 **[Try FileFlow Online](https://fileflow-k3e6.onrender.com/)**  
💻 **[View the FileFlow GitHub Repository](https://github.com/Burcu-weining/FileFlow)**

## Overview

The FileFlow Chrome Extension is part of the larger FileFlow project, which provides file conversion through a web application, a desktop application, and a browser extension.

The extension offers a convenient popup interface for everyday file conversions using the same Python-based conversion engine as the FileFlow website.

**Current version:** v0.1.0 — Developer Preview

## Features

- Convert files directly from the Chrome toolbar.
- Upload files using drag-and-drop or the file browser.
- Convert between JPG, PNG, and WEBP.
- Convert supported images to PDF.
- Convert single-page PDFs to JPG or PNG.
- Convert multi-page PDFs into ZIP archives.
- Preview converted images before downloading.
- Download converted files directly to your computer.
- Remove and replace selected files.
- Receive validation and conversion error messages.
- Connect securely to the FileFlow API over HTTPS.

## Supported File Formats

| Input Format | Available Output Formats |
|---|---|
| JPG / JPEG | JPG, PNG, WEBP, PDF |
| PNG | JPG, PNG, WEBP, PDF |
| WEBP | JPG, PNG, WEBP, PDF |
| PDF | JPG, PNG |

**Note:** Multi-page PDF conversions produce a ZIP archive containing the converted images.

## Installation — Free Developer Version

The FileFlow Chrome Extension is currently available for manual installation through GitHub.

You do not need to pay, create an account, or install Python.

### Step 1 — Download FileFlow

1. Open the [FileFlow GitHub Repository](https://github.com/Burcu-weining/FileFlow).
2. Click the green **Code** button.
3. Select **Download ZIP**.
4. Extract the downloaded ZIP file.
5. Open the extracted project folder and locate the `extension` folder.

### Step 2 — Open Chrome Extensions

1. Open Google Chrome.
2. Enter `chrome://extensions` in the address bar.
3. Enable **Developer mode** in the top-right corner.
4. Click **Load unpacked**.

### Step 3 — Install FileFlow

1. Select the `extension` folder containing `manifest.json`.
2. Confirm the folder selection.
3. The FileFlow extension should appear in your extensions list.
4. Click the puzzle-piece icon in Chrome's toolbar.
5. Pin FileFlow for easy access.

**Installation complete!** You can now access FileFlow directly from your browser toolbar.

Developer mode is required because this version has not yet been published to the Chrome Web Store. Only install extensions from sources you trust.

## How to Use

1. Click the FileFlow extension icon in Chrome.
2. Select or drag and drop a JPG, PNG, WEBP, or PDF file.
3. Choose your desired output format.
4. Click **Convert File**.
5. Preview the result if the output is an image.
6. Click **Download Converted File** to save it.

**Important:** Keep the extension popup open while the conversion is running. Closing it clears the temporary popup state and any result that has not been downloaded.

## How It Works

```text
Chrome Toolbar
      |
      v
FileFlow Extension Popup
(HTML / CSS / JavaScript)
      |
      | HTTPS file upload
      v
FileFlow FastAPI Backend
(Hosted on Render)
      |
      +------------------+
      |                  |
      v                  v
    Pillow             PyMuPDF
      |                  |
      v                  v
Image / PDF Output   Image / ZIP Output
      |
      v
Download to Browser
```

The extension acts as a lightweight frontend. File conversion is performed by the existing FileFlow API rather than directly inside Chrome.

**API endpoint:**

`https://fileflow-k3e6.onrender.com/convert`

## Privacy and Security

FileFlow is an independent project currently under active development.

- Files selected for conversion are uploaded to the FileFlow server hosted on Render.
- Files are processed in temporary server directories, which the application is designed to clean up after requests.
- The extension requests host access only to the FileFlow Render domain.
- No background scripts or remotely hosted JavaScript are required.
- No additional Chrome API permissions are requested in the current version.
- File uploads are limited to 10 MiB.
- The backend includes file validation, rate limiting, conversion timeouts, and processing resource safeguards.
- Downloaded results are handled through the browser.

**Privacy notice:** Do not upload confidential, sensitive, or private documents while the public service is still undergoing security and reliability testing.

## Performance

FileFlow uses Render's free hosting tier.

The backend may become inactive after a period without requests. As a result, the first conversion after inactivity may take longer while the server restarts.

Subsequent requests may be faster, depending on the file size, conversion format, and server availability.

## Troubleshooting

### The extension does not appear in Chrome

- Confirm that Developer mode is enabled.
- Make sure you selected the folder containing `manifest.json`.
- Open `chrome://extensions` and check for any installation errors.

### Conversion takes a long time

The Render server may be waking up after inactivity. Keep the popup open while the request completes.

### Conversion fails

Check that:

- The file is JPG, JPEG, PNG, WEBP, or PDF.
- The file is within the 10 MiB upload limit.
- The selected output format is supported.
- The FileFlow server is available.

Large or complex files may also exceed backend processing limits.

### The downloaded file disappears

Converted results are kept temporarily in the popup. Download the file before closing the extension.

## Development

The extension source code is located in:

```text
extension/
├── manifest.json
├── popup.html
├── popup.css
├── popup.js
└── README.md
```

The extension is built using:

- HTML
- CSS
- JavaScript
- Chrome Extensions Manifest V3
- Fetch API
- FileFlow FastAPI backend

To test local changes:

1. Edit the extension files in VS Code.
2. Open `chrome://extensions`.
3. Find FileFlow.
4. Click **Reload**.
5. Reopen the extension popup to test your changes.

## Future Improvements

- Custom Chrome toolbar icon.
- Improved loading indicators and conversion progress feedback.
- Automated browser-extension testing.
- Better handling of inactive hosting servers.
- Additional supported conversion formats.
- Chrome Web Store publication.

## Project Status

**Developer Preview — v0.1.0**

The Chrome extension works through manual installation and connects to the publicly accessible FileFlow API.

It has not yet been published to the Chrome Web Store and is not presented as a fully security-audited production application.

Developed as part of the independent **FileFlow software engineering portfolio project**.

[GitHub Repository](https://github.com/Burcu-weining/FileFlow) | [Live Web Application](https://fileflow-k3e6.onrender.com/)
