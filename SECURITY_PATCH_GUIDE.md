# FileFlow Security Patch — Milestone 29, Part 1

This patch updates four files (including two newly created files). It is intended for the advanced FileFlow version that contains `api/advanced_worker.py` and `app/advanced.py`.

## What changed

- `api/upload_validation.py` (new): performs inexpensive file-signature checks for JPG, PNG, WEBP, PDF, HEIC/HEIF, and AVIF. These are preliminary checks only, not a guarantee of safe or well-formed files.
- `api/server.py`: uses signature validation for `/convert`, `/convert-advanced`, `/convert-batch`, and `/pdf-tools`; restricts output to the request folder; avoids showing internal exceptions from conversion workers.
- `api/advanced_worker.py`: bounds total uncompressed batch output and rejects oversized ZIPs while building them; deletes intermediate image files after packing; returns a distinct output-limit exit code.
- `tests/test_upload_security_advanced.py` (new): tests mismatched file signatures, valid image/PDF headers, batch ZIP integrity and, where SlowAPI is installed, HTTP error handling.

## On your Mac

1. Make sure you are on `security/fileflow-audit`. Create a backup or commit any existing uncommitted changes first.
2. Unzip the patch into the root of `~/fileflow`, allowing the three API files and the tests directory to merge. Do not replace the entire project folder, `.git`, or `.venv`.
3. `source .venv/bin/activate`
4. `python -m pip install -r requirements.txt`
5. `python -m pytest tests/ -q`
6. `python -m uvicorn api.server:app --reload`, then exercise single image conversion, batch conversion, PDF Tools, a corrupted-file upload, and output downloads at http://127.0.0.1:8000/web/.
7. Review with `git diff -- api/server.py api/advanced_worker.py` and `git status`.

Only after successful validation: `git add api/server.py api/advanced_worker.py api/upload_validation.py tests/test_upload_security_advanced.py` then commit and push the security branch. Do not merge into `main` until tested.

## Outstanding issues before wider public use

- Multipart parsing occurs before the FastAPI endpoint's upload-size checks. Add upstream body-size limits in a reverse proxy/hosting layer for stronger DoS protection.
- Signature checks reject obvious mismatches but are not full media validation; parsers still require sandboxing, updated libraries, and runtime controls.
- Worker and ZIP output limits constrain finished artifacts, not peak memory/disk use during codec processing. Review disk quotas, server resource usage and temporary file cleanup under failures.
- IP-address rate limiting behind Render's proxy may group users unexpectedly and is per process.
- On Render's 512 MB instance, verify real batch and PDF workloads after deployment; do not rely on passing unit tests alone.
- HEIC/AVIF availability depends on installed codecs and the Linux deployment image.
- Test Windows build and Chrome extension after web backend changes.
