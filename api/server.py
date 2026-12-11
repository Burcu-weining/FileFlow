import os
import json
import re
import subprocess
import sys
from fastapi import Request
from api.request_limits import UploadBodyLimitMiddleware
from fastapi.responses import JSONResponse
from slowapi import Limiter
from slowapi.errors import RateLimitExceeded
from slowapi.util import get_remote_address
from fastapi.responses import RedirectResponse
from pathlib import Path
from tempfile import TemporaryDirectory
from threading import BoundedSemaphore

from fastapi import FastAPI, File, Form, HTTPException, UploadFile
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles
from starlette.background import BackgroundTask

from app.converter import convert_image, SUPPORTED_FORMATS
from app.pdf_converter import convert_pdf
from app.advanced import recommended_format
from api.upload_validation import validate_upload_signature, InvalidFileContent


# Create the FileFlow API
app = FastAPI(title="FileFlow API")
app.add_middleware(UploadBodyLimitMiddleware)
# Rate limiting for conversion requests
limiter = Limiter(key_func=get_remote_address)
app.state.limiter = limiter


@app.exception_handler(RateLimitExceeded)
async def rate_limit_handler(request: Request, exc: RateLimitExceeded):
    return JSONResponse(
        status_code=429,
        content={
            "detail": (
                "Too many conversions. "
                "Please try again in one minute."
            )
        },
        headers={"Retry-After": "60"}
    )


# Resource limits
MAX_FILE_SIZE = 10 * 1024 * 1024
MAX_OUTPUT_SIZE = 50 * 1024 * 1024

MAX_CONCURRENT_CONVERSIONS = int(
    os.getenv("FILEFLOW_MAX_CONVERSIONS", "2")
)

conversion_slots = BoundedSemaphore(
    MAX_CONCURRENT_CONVERSIONS
)

# Accepted input file extensions
ALLOWED_EXTENSIONS = {
    ".jpg",
    ".jpeg",
    ".png",
    ".webp",
    ".pdf"
}


# Serve the FileFlow website
app.mount(
    "/web",
    StaticFiles(directory="web", html=True),
    name="web"
)


from fastapi.responses import RedirectResponse

@app.get("/")
def home():
    """Redirect visitors to the FileFlow website."""
    return RedirectResponse(url="/web/")

    
@app.get("/health")
def health_check():
    """Check whether the FileFlow API is running."""

    return {
        "status": "healthy",
        "service": "FileFlow"
    }


CONVERSION_TIMEOUT_SECONDS = 25


def run_conversion(input_path, output_format):
    """Run conversion with a timeout when isolation is enabled."""

    # Preserve the existing in-process behavior for local tests.
    # Render will explicitly enable subprocess isolation.
    use_worker = os.getenv(
        "FILEFLOW_USE_SUBPROCESS", "0"
    ) == "1"

    if not use_worker:
        if input_path.suffix.lower() == ".pdf":
            return convert_pdf(input_path, output_format)

        return convert_image(input_path, output_format)

    command = [
        sys.executable,
        "-m",
        "api.conversion_worker",
        str(input_path),
        output_format
    ]

    try:
        result = subprocess.run(
            command,
            capture_output=True,
            text=True,
            timeout=CONVERSION_TIMEOUT_SECONDS,
            check=False
        )

    except subprocess.TimeoutExpired as error:
        raise HTTPException(
            status_code=504,
            detail=(
                "Conversion took too long. "
                "Maximum processing time is 25 seconds."
            )
        ) from error

    if result.returncode == 2:
        message = result.stderr.strip()

        if message.startswith("VALIDATION: "):
            message = message.removeprefix("VALIDATION: ")

        raise HTTPException(
            status_code=400,
            detail="The uploaded file could not be converted."
        )
        
        
    if result.returncode == 3:
       raise HTTPException(
        status_code=503,
        detail=(
            "Conversion exceeded available memory. "
            "Please try a smaller file."
        )
    )

    if result.returncode != 0:
       raise HTTPException(
        status_code=500,
        detail=(
            "Conversion could not be completed. "
            "Please try a smaller file."
        )
    )
    output_name = result.stdout.strip()

    if not output_name:
        raise HTTPException(
            status_code=500,
            detail="Conversion produced no output."
        )

    output_path = Path(output_name).resolve()

    # Only accept a converted file inside the upload folder
    if output_path.parent != input_path.parent.resolve():
        raise HTTPException(
            status_code=500,
            detail="Invalid conversion output location."
        )

    return output_path

@app.post("/convert")
@limiter.limit("20/minute")
def convert_file(
    request: Request,
    file: UploadFile = File(...),
    output_format: str = Form(...)
):
    """Upload, convert, and download a file safely."""

    # Standardize the requested output format
    output_format = output_format.strip().upper()

    # Check the output format
    if output_format not in SUPPORTED_FORMATS:
        raise HTTPException(
            status_code=400,
            detail="Unsupported output format."
        )

    # Safely extract the filename
    filename = Path(
        (file.filename or "upload").replace("\\", "/")
    ).name

    extension = Path(filename).suffix.lower()

    # Check the input format
    if extension not in ALLOWED_EXTENSIONS:
        raise HTTPException(
            status_code=400,
            detail="Unsupported input format."
        )

    # PDF input supports JPG and PNG output only
    if extension == ".pdf":
        if output_format not in ("PNG", "JPG"):
            raise HTTPException(
                status_code=400,
                detail="PDF can only convert to PNG or JPG."
            )

    # Check whether a conversion slot is available
    slot_acquired = conversion_slots.acquire(
        blocking=False
    )

    if not slot_acquired:
        raise HTTPException(
            status_code=503,
            detail=(
                "FileFlow is busy. "
                "Please try again shortly."
            ),
            headers={"Retry-After": "5"}
        )

    temp_dir = None

    try:
        # Create a temporary folder for the uploaded file
        temp_dir = TemporaryDirectory()
        folder = Path(temp_dir.name)

        input_path = folder / f"input{extension}"

        # Save the upload in chunks with a size limit
        total_size = 0

        with input_path.open("wb") as destination:

            while True:
                chunk = file.file.read(1024 * 1024)

                if not chunk:
                    break

                total_size += len(chunk)

                if total_size > MAX_FILE_SIZE:
                    raise HTTPException(
                        status_code=413,
                        detail="Maximum file size is 10 MB."
                    )

                destination.write(chunk)

        # Reject obvious extension/content mismatches before conversion.
        try:
            validate_upload_signature(input_path)
        except InvalidFileContent as error:
            raise HTTPException(400, str(error)) from error

        # Convert using the appropriate engine
        output_path = run_conversion(
            input_path,
            output_format
        )

        output_path = Path(output_path)

        # Validate the converted output is inside this request directory.
        if output_path.resolve().parent != folder.resolve():
            raise HTTPException(500, "Invalid conversion output location.")
        if not output_path.is_file():
            raise HTTPException(
                status_code=500,
                detail="Conversion did not produce a file."
            )

        # Check the final download size
        if output_path.stat().st_size > MAX_OUTPUT_SIZE:
            raise HTTPException(
                status_code=413,
                detail=(
                    "Converted file is too large. "
                    "Maximum output size is 50 MB."
                )
            )

        # Set the filename for the download
        download_name = (
            Path(filename).stem + output_path.suffix
        )

        # Identify the file type
        media_types = {
            ".zip": "application/zip",
            ".pdf": "application/pdf",
            ".png": "image/png",
            ".jpg": "image/jpeg",
            ".jpeg": "image/jpeg",
            ".webp": "image/webp"
        }

        media_type = media_types.get(
            output_path.suffix.lower(),
            "application/octet-stream"
        )

        # Clean up after the download finishes
        response = FileResponse(
            path=output_path,
            filename=download_name,
            media_type=media_type,
            background=BackgroundTask(temp_dir.cleanup)
        )

        # Cleanup now belongs to the response
        temp_dir = None

        return response

    except HTTPException:
        # Preserve the correct HTTP status code
        raise

    except (ValueError, OSError) as error:
        # Handle invalid or corrupted files
        raise HTTPException(
            status_code=400,
            detail="The uploaded file could not be converted."
        ) from error

    finally:
        # Free the conversion slot
        conversion_slots.release()

        # Close the uploaded file
        file.file.close()

        # Clean up if the request failed
        if temp_dir is not None:
            temp_dir.cleanup()


# --- FileFlow Plus: isolated advanced operations ---
MAX_BATCH_FILES = 5
MAX_BATCH_BYTES = 20 * 1024 * 1024


def _advanced_job(spec, folder):
    """Execute advanced jobs in a bounded worker; never in FastAPI itself."""
    spec_path = folder / 'job.json'
    spec_path.write_text(json.dumps(spec), encoding='utf-8')
    try:
        result = subprocess.run(
            [sys.executable, '-m', 'api.advanced_worker', str(spec_path)],
            capture_output=True, text=True,
            timeout=CONVERSION_TIMEOUT_SECONDS, check=False
        )
    except subprocess.TimeoutExpired as exc:
        raise HTTPException(504, 'Conversion timed out after 25 seconds.') from exc
    if result.returncode == 2:
        raise HTTPException(400, 'One or more files could not be processed.')
    if result.returncode == 3:
        raise HTTPException(503, 'Conversion exceeded available memory.')
    if result.returncode == 4:
        raise HTTPException(413, 'Converted batch exceeds the 50 MB output limit.')
    if result.returncode != 0:
        raise HTTPException(500, 'Conversion failed in the processing worker.')
    output = Path(result.stdout.strip()).resolve()
    if output.parent != folder.resolve() or not output.is_file():
        raise HTTPException(500, 'Worker returned an invalid output file.')
    if output.stat().st_size > MAX_OUTPUT_SIZE:
        raise HTTPException(413, 'Converted output exceeds 50 MB.')
    return output


def _save_upload(upload, folder, number, extensions, max_bytes, budget):
    """Save each upload under an internally generated name with byte limits."""
    try:
        suffix = Path((upload.filename or '').replace('\\', '/')).suffix.lower()
        if suffix not in extensions:
            raise HTTPException(400, f'Unsupported file format: {suffix or "unknown"}')
        path = folder / f'upload_{number:02d}{suffix}'
        total = 0
        with path.open('wb') as destination:
            while chunk := upload.file.read(1024 * 1024):
                total += len(chunk)
                budget[0] += len(chunk)
                if total > max_bytes or budget[0] > MAX_BATCH_BYTES:
                    raise HTTPException(413, 'File or batch exceeds upload limit.')
                destination.write(chunk)
        if not total:
            raise HTTPException(400, 'Empty files are not supported.')
        try:
            validate_upload_signature(path)
        except InvalidFileContent as error:
            raise HTTPException(400, str(error)) from error
        return path
    finally:
        upload.file.close()


def _run_advanced_request(uploads, mode, fmt=None, quality=82, target_kb=None,
                          operation=None, pages='', rotation=90):
    if not 1 <= len(uploads) <= MAX_BATCH_FILES:
        raise HTTPException(400, 'Select between 1 and 5 files.')
    if mode == 'batch' and fmt not in {'JPG', 'PNG', 'WEBP', 'PDF', 'AVIF'}:
        raise HTTPException(400, 'Unsupported batch output format.')
    if mode == 'image' and fmt not in {'JPG', 'PNG', 'WEBP', 'PDF', 'AVIF'}:
        raise HTTPException(400, 'Unsupported output format.')
    if not 20 <= quality <= 95:
        raise HTTPException(400, 'Quality must be 20-95.')
    if target_kb is not None and not 30 <= target_kb <= 10000:
        raise HTTPException(400, 'Target size must be 30-10000 KB.')
    if mode == 'pdf' and operation not in {'merge', 'split', 'extract', 'rotate'}:
        raise HTTPException(400, 'Invalid PDF operation.')
    if mode == 'pdf' and (operation == 'merge') != (len(uploads) >= 2):
        raise HTTPException(400, 'Merge requires 2-5 PDFs; other tools require one PDF.')
    if mode == 'batch' and any(Path(f.filename or '').suffix.lower() == '.pdf' for f in uploads):
        raise HTTPException(400, 'Batch mode supports images only; use PDF Tools for PDFs.')

    if not conversion_slots.acquire(blocking=False):
        raise HTTPException(503, 'FileFlow is busy. Please retry soon.')
    temp_dir = None
    try:
        temp_dir = TemporaryDirectory()
        folder = Path(temp_dir.name)
        extensions = {'.pdf'} if mode == 'pdf' else {'.jpg', '.jpeg', '.png', '.webp', '.avif', '.heic', '.heif'}
        budget = [0]
        paths = []
        for i, upload in enumerate(uploads):
            paths.append(_save_upload(upload, folder, i, extensions, MAX_FILE_SIZE, budget))
        spec = {'folder': str(folder), 'files': [p.name for p in paths], 'mode': mode,
                'format': fmt, 'quality': quality, 'target_kb': target_kb,
                'operation': operation, 'pages': pages, 'rotation': rotation}
        output = _advanced_job(spec, folder)
        media_types = {'.zip': 'application/zip', '.pdf': 'application/pdf',
                       '.png': 'image/png', '.jpg': 'image/jpeg',
                       '.webp': 'image/webp', '.avif': 'image/avif'}
        # Background cleanup runs after streaming the response.
        response = FileResponse(
            output, filename=output.name, media_type=media_types.get(output.suffix, 'application/octet-stream'),
            background=BackgroundTask(temp_dir.cleanup)
        )
        temp_dir = None
        return response
    finally:
        conversion_slots.release()
        if temp_dir is not None:
            temp_dir.cleanup()
        for upload in uploads:
            upload.file.close()


@app.post('/convert-advanced')
@limiter.limit('20/minute')
def convert_advanced_endpoint(
    request: Request,
    file: UploadFile = File(...),
    output_format: str = Form('WEBP'),
    quality: int = Form(82),
    target_kb: int | None = Form(None),
):
    return _run_advanced_request([file], 'image', fmt=output_format.upper(), quality=quality, target_kb=target_kb)


@app.post('/convert-batch')
@limiter.limit('8/minute')
def convert_batch_endpoint(
    request: Request,
    files: list[UploadFile] = File(...),
    output_format: str = Form('WEBP'),
    quality: int = Form(82),
    target_kb: int | None = Form(None),
):
    return _run_advanced_request(files, 'batch', fmt=output_format.upper(), quality=quality, target_kb=target_kb)


@app.post('/pdf-tools')
@limiter.limit('8/minute')
def pdf_tools_endpoint(
    request: Request,
    files: list[UploadFile] = File(...),
    operation: str = Form('merge'),
    pages: str = Form('1'),
    rotation: int = Form(90),
):
    return _run_advanced_request(files, 'pdf', operation=operation.lower(), pages=pages, rotation=rotation)


@app.get('/recommend')
@limiter.limit('30/minute')
def recommend(request: Request, goal: str = 'small', extension: str = '.jpg'):
    if len(goal) > 32 or len(extension) > 12:
        raise HTTPException(400, 'Invalid recommendation request.')
    fmt, reason = recommended_format(goal, extension)
    return {'format': fmt, 'reason': reason}
