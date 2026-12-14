"""Idempotently connect UploadBodyLimitMiddleware to FileFlow api/server.py.

Run from project root: python scripts/apply_request_limit.py
"""
from pathlib import Path

server_file = Path('api/server.py')
if not server_file.is_file():
    raise SystemExit('ERROR: Run this from the root of your fileflow project.')

source = server_file.read_text(encoding='utf-8')
import_line = 'from api.request_limits import UploadBodyLimitMiddleware'
register_line = 'app.add_middleware(UploadBodyLimitMiddleware)'

if import_line not in source:
    anchor = 'from fastapi import Request'
    if source.count(anchor) != 1:
        raise SystemExit('ERROR: Could not find exactly one FastAPI Request import. No changes made.')
    source = source.replace(anchor, anchor + '\n' + import_line, 1)

if register_line not in source:
    anchor = 'app = FastAPI(title="FileFlow API")'
    if source.count(anchor) != 1:
        raise SystemExit('ERROR: Could not locate FileFlow FastAPI app creation. No changes made.')
    source = source.replace(anchor, anchor + '\n' + register_line, 1)

server_file.write_text(source, encoding='utf-8')
print('FileFlow request body limit is installed. Review: git diff -- api/server.py')
