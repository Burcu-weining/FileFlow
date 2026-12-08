# FileFlow Plus — upgrade guide (developer preview)

This folder is an **upgraded copy** of your uploaded FileFlow repository. It is not deployed to Render or GitHub automatically. Keep a backup of your current working version.

## New functionality

- **Website:** Batch image conversion (up to 5 images, 10 MiB each and 20 MiB total) into a ZIP archive. PDF input stays separate from image batch mode.
- **PDF toolkit:** Merge 2–5 PDFs (40-page combined limit); split one PDF into a ZIP of individual PDFs (20-page limit); extract selected pages; rotate all pages.
- **Enhanced image conversion:** Image quality setting for JPG/WEBP/AVIF, best-effort KB size target for these lossy formats, before/after website preview, and input/output size comparison.
- **Smart format recommendation:** Simple explainable recommendations for smaller size, transparency, lossless quality, and document sharing.
- **New formats (where available):** AVIF as input/output with compatible Pillow builds; HEIC/HEIF as input with `pillow-heif`. No guarantee that every codec is available on every operating system.
- **Chrome extension:** Quality slider, AVIF/HEIC selection and Smart Convert recommendation. Batch and PDF tools live on the full website for now.
- **Desktop app and Windows build:** Existing implementation is retained unchanged; advanced options are in the website and extension first.

## Deliberately **not** enabled yet

- **SVG uploads**: potentially unsafe on public servers because SVG documents can reference external resources. Add only after a separate security review/sandboxing design.
- **DOCX/PPTX/video/audio**: need new processing engines and more compute than Render Free reliably provides.
- **Automatic Chrome right-click conversion**: needs new Chrome permissions and separate privacy review.
- **Guaranteed target file size**: compression is best-effort; images that cannot reach the target at acceptable quality may be larger than requested.

## Upgrade safely on your Mac

1. Make a copy of your current `fileflow` folder, or create a new Git branch (`git switch -c feature/fileflow-plus`).
2. Copy the upgraded files from this package into your project, leaving local `.venv` and any private files untouched.
3. Activate your environment: `source .venv/bin/activate`.
4. Install the new dependencies: `python -m pip install -r requirements.txt`.
5. Run: `python -m pytest tests/ -v`. The existing tests should still pass; the new `tests/test_advanced.py` adds additional checks.
6. Start the development server: `FILEFLOW_USE_SUBPROCESS=1 python -m uvicorn api.server:app --reload`.
7. On your Mac, test the website at `http://127.0.0.1:8000/web/`. Try all three tabs before any push to GitHub.
8. Test the extension by reloading it in `chrome://extensions`; it points to the **current public Render API**, so new advanced features will not work until the backend is deployed.
9. Only after tests and local manual checks succeed, commit/push the upgrade. Confirm that Render deploys it and that the old `/convert` route still works.

## Hosting caution

These new operations use a separate bounded subprocess, the existing 25-second timeout and the existing single conversion slot (when `FILEFLOW_MAX_CONVERSIONS=1`). Render's 512 MiB free plan may still run out of memory; AVIF and HEIC codecs require additional testing on actual Linux. Do not immediately advertise these features as production-safe. Prefer non-sensitive test uploads.

## Existing routes kept

`GET /`, `GET /health`, `POST /convert`, `GET /web/`, and the original desktop functions are preserved.

## Additional API routes

| Route | Form fields | Result |
|---|---|---|
| `POST /convert-advanced` | `file`, `output_format`, `quality` (20–95), optional `target_kb` | Image or PDF |
| `POST /convert-batch` | repeated `files`, `output_format`, `quality`, optional `target_kb` | ZIP |
| `POST /pdf-tools` | repeated `files`, `operation` (`merge`, `split`, `extract`, `rotate`), `pages`, `rotation` | PDF or ZIP |
| `GET /recommend` | `goal` (`small`, `quality`, `transparency`, `document`), `extension` | JSON |

## Validation status

- Syntax validation for newly added Python files: completed.
- Core conversion / PDF operations: directly exercised in the build environment.
- JavaScript syntax checks: completed.
- **Full original FastAPI pytest suite: not run in the build environment**, because its `slowapi` package could not be installed without network access. Run the full suite in your existing FileFlow virtual environment before deploying.
