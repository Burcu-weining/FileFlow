"""Security regression tests for FileFlow's advanced conversion endpoints."""
from io import BytesIO
from pathlib import Path
from zipfile import ZipFile

import pytest
from PIL import Image
from api.upload_validation import InvalidFileContent, validate_upload_signature
from api.advanced_worker import OutputLimitExceeded, perform_job


def test_rejects_disguised_pdf(tmp_path):
    sample = tmp_path / "looks_like.pdf"
    sample.write_bytes(b"not actually a PDF")
    with pytest.raises(InvalidFileContent):
        validate_upload_signature(sample)


def test_rejects_disguised_image(tmp_path):
    sample = tmp_path / "looks_like.png"
    sample.write_bytes(b"just a name with the png extension")
    with pytest.raises(InvalidFileContent):
        validate_upload_signature(sample)


def test_accepts_real_image_and_pdf(tmp_path):
    image = tmp_path / "valid.png"
    Image.new("RGB", (8, 8), "blue").save(image)
    validate_upload_signature(image)
    pdf = tmp_path / "valid.pdf"
    pdf.write_bytes(b"%PDF-1.4\n%%EOF\n")
    validate_upload_signature(pdf)


def test_rejects_wrong_avif_brand(tmp_path):
    sample = tmp_path / "disguised.avif"
    sample.write_bytes(bytes.fromhex("000000186674797068656963000000006865696300000000"))
    with pytest.raises(InvalidFileContent):
        validate_upload_signature(sample)


def test_batch_archive_is_readable(tmp_path):
    for i in range(2):
        Image.new("RGB", (20, 20), "blue").save(tmp_path / f"upload_{i:02}.png")
    spec = {"folder": str(tmp_path), "files": ["upload_00.png", "upload_01.png"],
            "mode": "batch", "format": "WEBP", "quality": 82, "target_kb": None}
    result = perform_job(spec)
    with ZipFile(result) as archive:
        assert len(archive.namelist()) == 2
        assert archive.testzip() is None


def test_single_upload_rejects_disguised_png():
    pytest.importorskip('slowapi')
    from fastapi.testclient import TestClient
    from api.server import app
    response = TestClient(app).post(
        '/convert',
        files={'file': ('fake.png', BytesIO(b'not an image'), 'image/png')},
        data={'output_format': 'JPG'},
    )
    assert response.status_code == 400
    assert 'contents' in response.json()['detail'].lower()


def test_advanced_upload_rejects_disguised_pdf():
    pytest.importorskip('slowapi')
    from fastapi.testclient import TestClient
    from api.server import app
    response = TestClient(app).post(
        '/pdf-tools',
        files={'files': ('fake.pdf', BytesIO(b'not a pdf'), 'application/pdf')},
        data={'operation': 'rotate', 'rotation': '90'},
    )
    assert response.status_code == 400
    assert 'contents' in response.json()['detail'].lower()


def test_converter_exception_does_not_disclose_paths(monkeypatch):
    pytest.importorskip('slowapi')
    from fastapi.testclient import TestClient
    from api import server
    img = BytesIO()
    Image.new('RGB', (8, 8), 'blue').save(img, format='PNG')
    def private_error(*args, **kwargs):
        raise ValueError('secret /private/server/credentials.txt')
    monkeypatch.setattr(server, 'run_conversion', private_error)
    response = TestClient(server.app).post(
        '/convert',
        files={'file': ('valid.png', BytesIO(img.getvalue()), 'image/png')},
        data={'output_format': 'JPG'},
    )
    assert response.status_code == 400
    assert '/private/' not in response.json()['detail']
