"""Cheap signature checks before sending uploaded files to conversion workers.

These checks reject obvious extension/content mismatches; they are NOT a
replacement for full decoding within an isolated, resource-limited worker.
"""
from pathlib import Path


class InvalidFileContent(ValueError):
    """The uploaded bytes do not match the declared extension."""


def validate_upload_signature(path: Path) -> None:
    path = Path(path)
    suffix = path.suffix.lower()
    with path.open("rb") as handle:
        header = handle.read(4096)

    if suffix in (".jpg", ".jpeg"):
        valid = header.startswith(b"\xff\xd8\xff")
    elif suffix == ".png":
        valid = header.startswith(b"\x89PNG\r\n\x1a\n")
    elif suffix == ".webp":
        valid = len(header) >= 12 and header[:4] == b"RIFF" and header[8:12] == b"WEBP"
    elif suffix == ".pdf":
        valid = b"%PDF-" in header[:1024]
    elif suffix in (".heic", ".heif", ".avif"):
        # ISO BMFF: the first box must be an ftyp with compatible HEIF/AVIF brands.
        valid = False
        if len(header) >= 16 and header[4:8] == b"ftyp":
            box_length = int.from_bytes(header[:4], "big")
            if 16 <= box_length <= len(header):
                brands = [header[8:12]] + [
                    header[i:i+4] for i in range(16, box_length, 4)
                    if len(header[i:i+4]) == 4
                ]
                if suffix == ".avif":
                    valid = any(b in (b"avif", b"avis") for b in brands)
                else:
                    valid = any(b in (
                        b"heic", b"heix", b"hevc", b"hevx", b"heim", b"heis",
                        b"hevm", b"hevs", b"mif1", b"msf1"
                    ) for b in brands)
    else:
        raise InvalidFileContent("Unsupported file type.")

    if not valid:
        raise InvalidFileContent("File contents do not match the file extension.")
