"""FileFlow advanced conversion core tests; requires Pillow and PyMuPDF."""
from io import BytesIO
from pathlib import Path
from zipfile import ZipFile

import pytest
import pymupdf
from PIL import Image

from app.advanced import convert_advanced, recommended_format
from app.pdf_tools import parse_pages, pdf_operation, split_pdf_pages
from api.advanced_worker import perform_job


def test_compression_and_no_overwrite(tmp_path):
    path = tmp_path / 'photo.png'
    Image.new('RGB', (60, 60), 'red').save(path)
    first = convert_advanced(path, 'WEBP', quality=50)
    second = convert_advanced(path, 'WEBP', quality=50)
    assert first != second and first.exists() and second.exists()
    with Image.open(first) as result:
        assert result.format == 'WEBP'
    assert path.exists()


def test_target_size_validation(tmp_path):
    path = tmp_path / 'photo.png'
    Image.new('RGB', (50, 50), 'red').save(path)
    with pytest.raises(ValueError, match='Target size'):
        convert_advanced(path, 'PNG', target_kb=50)


def test_smart_recommendation():
    assert recommended_format('small', '.jpg')[0] == 'WEBP'
    assert recommended_format('transparency', '.png')[0] == 'PNG'
    assert recommended_format('document', '.jpg')[0] == 'PDF'


def _pdf(path, pages=2):
    with pymupdf.open() as doc:
        for _ in range(pages):
            doc.new_page()
        doc.save(path)


def test_pdf_merge_extract_rotate(tmp_path):
    a, b = tmp_path / 'a.pdf', tmp_path / 'b.pdf'
    _pdf(a, 2); _pdf(b, 1)
    merged = pdf_operation([a, b], 'merge')
    with pymupdf.open(merged) as doc:
        assert doc.page_count == 3
    extracted = pdf_operation([a], 'extract', pages='2')
    with pymupdf.open(extracted) as doc:
        assert doc.page_count == 1
    rotated = pdf_operation([a], 'rotate', rotation=90)
    with pymupdf.open(rotated) as doc:
        assert doc[0].rotation == 90


def test_pdf_split_zip(tmp_path):
    source = tmp_path / 'many.pdf'
    _pdf(source, 3)
    archive_path = split_pdf_pages(source)
    with ZipFile(archive_path) as z:
        assert len(z.namelist()) == 3
        for name in z.namelist():
            with pymupdf.open(stream=z.read(name), filetype='pdf') as d:
                assert d.page_count == 1


def test_invalid_page_selection():
    with pytest.raises(ValueError):
        parse_pages('1,3-5', 4)
    with pytest.raises(ValueError):
        parse_pages('1,1', 4)


def test_batch_zip(tmp_path):
    for i in range(2):
        Image.new('RGB', (40, 40), 'blue').save(tmp_path / f'upload_{i:02d}.png')
    spec = {'folder': str(tmp_path), 'files': ['upload_00.png', 'upload_01.png'],
            'mode': 'batch', 'format': 'WEBP', 'quality': 82, 'target_kb': None}
    result = perform_job(spec)
    with ZipFile(result) as z:
        assert len(z.namelist()) == 2
        for name in z.namelist():
            with Image.open(BytesIO(z.read(name))) as image:
                assert image.format == 'WEBP'
