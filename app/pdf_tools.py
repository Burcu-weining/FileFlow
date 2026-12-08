"""Bounded PDF operations performed on temporary uploaded copies."""
from pathlib import Path
from tempfile import TemporaryDirectory
import pymupdf
from app.pdf_converter import publish_file

MAX_TOTAL_PAGES = 40


def _open_checked(path):
    doc = pymupdf.open(path)
    if doc.needs_pass:
        doc.close()
        raise ValueError('Password-protected PDFs are not supported.')
    if doc.page_count == 0 or doc.page_count > MAX_TOTAL_PAGES:
        doc.close()
        raise ValueError('PDF must contain 1 to 40 pages.')
    return doc


def pdf_operation(paths, operation, pages='', rotation=90):
    paths = [Path(p) for p in paths]
    if not paths or any(p.suffix.lower() != '.pdf' for p in paths):
        raise ValueError('Select PDF files.')
    if operation not in {'merge', 'extract', 'rotate', 'split'}:
        raise ValueError('Unknown PDF operation.')
    if operation == 'merge' and not 2 <= len(paths) <= 5:
        raise ValueError('Merge requires 2 to 5 PDFs.')
    if operation != 'merge' and len(paths) != 1:
        raise ValueError('This tool requires one PDF.')
    if rotation not in {90, 180, 270}:
        raise ValueError('Rotation must be 90, 180 or 270 degrees.')

    with TemporaryDirectory(dir=paths[0].parent, prefix='.ff-pdf-') as tmp:
        temp_file = Path(tmp) / 'result.pdf'
        with pymupdf.open() as out:
            if operation == 'merge':
                total = 0
                for path in paths:
                    with _open_checked(path) as doc:
                        total += doc.page_count
                        if total > MAX_TOTAL_PAGES:
                            raise ValueError('Merged PDF exceeds 40 pages.')
                        out.insert_pdf(doc)
            else:
                with _open_checked(paths[0]) as doc:
                    if operation == 'extract':
                        selections = parse_pages(pages, doc.page_count)
                        for index in selections:
                            out.insert_pdf(doc, from_page=index, to_page=index)
                    elif operation == 'rotate':
                        out.insert_pdf(doc)
                        for page in out:
                            page.set_rotation((page.rotation + rotation) % 360)
                    elif operation == 'split':
                        # Splitting extracts requested pages as a single PDF; for one-PDF-per-page
                        # see split_pdf_pages below.
                        selections = parse_pages(pages, doc.page_count)
                        for index in selections:
                            out.insert_pdf(doc, from_page=index, to_page=index)
            out.save(temp_file, garbage=3, deflate=True)
        return publish_file(temp_file, paths[0].with_name(paths[0].stem + '_' + operation + '.pdf'))


def parse_pages(selection, count):
    """1-indexed comma/range notation, preserving order, rejecting duplicates."""
    if not selection or len(selection) > 200:
        raise ValueError('Enter pages, e.g. 1,3-5.')
    pages = []
    for token in selection.split(','):
        token = token.strip()
        try:
            if '-' in token:
                left, right = map(int, token.split('-'))
                if left > right:
                    raise ValueError
                choices = range(left, right + 1)
            else:
                choices = [int(token)]
            for page in choices:
                if page < 1 or page > count or page in pages:
                    raise ValueError
                pages.append(page)
        except (ValueError, TypeError):
            raise ValueError('Invalid page selection; use e.g. 1,3-5 within the document.') from None
    if not pages:
        raise ValueError('No pages selected.')
    return [x - 1 for x in pages]


def split_pdf_pages(path):
    """Create an archive of individual PDF pages, bounded to 20 pages."""
    from zipfile import ZipFile, ZIP_DEFLATED
    from app.pdf_converter import publish_file
    path = Path(path)
    with _open_checked(path) as doc:
        if doc.page_count > 20:
            raise ValueError('Split supports at most 20 pages.')
        with TemporaryDirectory(dir=path.parent, prefix='.ff-split-') as tmp:
            folder = Path(tmp)
            zip_path = folder / 'pages.zip'
            with ZipFile(zip_path, 'w', ZIP_DEFLATED) as archive:
                for i in range(doc.page_count):
                    with pymupdf.open() as out:
                        out.insert_pdf(doc, from_page=i, to_page=i)
                        page_file = folder / f'page_{i+1:03d}.pdf'
                        out.save(page_file)
                        archive.write(page_file, arcname=page_file.name)
                        page_file.unlink()
            return publish_file(zip_path, path.with_name(path.stem + '_split.zip'))
