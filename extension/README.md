# FileFlow Chrome Extension (local development)

A Chrome Manifest V3 popup that sends a user-selected file to the existing FileFlow API.

## Install on macOS (no fee)
1. Open `chrome://extensions` in Chrome.
2. Enable **Developer mode** (top right).
3. Click **Load unpacked**.
4. Select the folder containing this `manifest.json` (the `extension` folder if copied into the FileFlow project).
5. Pin FileFlow using Chrome's Extensions (puzzle piece) menu.

## Try it
Click FileFlow, select a small JPG/PNG/WEBP/PDF, choose the output, click Convert, and download the result. Keep the popup open while conversion happens. It may take longer on Render's free tier after inactivity.

## Important
- Uploaded files are sent to `https://fileflow-k3e6.onrender.com/convert` for processing. Don't upload confidential files while the public service is under development.
- PDF inputs support JPG and PNG only. Multi-page PDF conversion returns ZIP.
- Upload limit: 10 MiB. Server limits and rate limiting also apply.
- The extension requests access only to the FileFlow Render domain.
- No additional Chrome permissions, background scripts, or external JavaScript are used.
- Popup state is temporary: closing the popup clears unsaved results. Download before closing.
- This is not yet a Chrome Web Store publication.
