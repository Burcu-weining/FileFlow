"""Run an advanced operation in an isolated subprocess.

The API writes a trusted job specification in a temporary request directory.
"""
import json
import sys
import traceback
from pathlib import Path
from zipfile import ZipFile, ZIP_DEFLATED

from api.resource_limits import apply_resource_limits
from app.advanced import convert_advanced
from app.pdf_tools import pdf_operation, split_pdf_pages


MAX_BATCH_OUTPUT_BYTES = 50 * 1024 * 1024


class OutputLimitExceeded(Exception):
    pass


def perform_job(spec):
    folder = Path(spec['folder'])
    files = [folder / f for f in spec['files']]
    mode = spec['mode']
    if mode == 'batch':
        out_path = folder / 'converted_files.zip'
        total_uncompressed = 0
        with ZipFile(out_path, 'w', ZIP_DEFLATED) as archive:
            for i, path in enumerate(files, 1):
                converted = convert_advanced(path, spec['format'], spec['quality'], spec['target_kb'])
                total_uncompressed += converted.stat().st_size
                if total_uncompressed > MAX_BATCH_OUTPUT_BYTES:
                    raise OutputLimitExceeded('Converted output exceeds 50 MB.')
                # Number prefixes avoid collisions for duplicate basenames.
                archive.write(converted, arcname=f'{i:02d}_{path.stem}{converted.suffix}')
                if out_path.stat().st_size > MAX_BATCH_OUTPUT_BYTES:
                    raise OutputLimitExceeded('ZIP output exceeds 50 MB.')
                converted.unlink()
        return out_path
    if mode == 'image':
        return convert_advanced(files[0], spec['format'], spec['quality'], spec['target_kb'])
    if mode == 'pdf':
        if spec['operation'] == 'split':
            return split_pdf_pages(files[0])
        return pdf_operation(files, spec['operation'], spec['pages'], spec['rotation'])
    raise ValueError('Unknown operation.')


def main():
    if len(sys.argv) != 2:
        return 1
    try:
        apply_resource_limits()
        spec = json.loads(Path(sys.argv[1]).read_text(encoding='utf-8'))
        result = perform_job(spec)
        print(result, flush=True)
        return 0
    except OutputLimitExceeded:
        print('RESOURCE: Converted output exceeds 50 MB.', file=sys.stderr)
        return 4
    except MemoryError:
        print('RESOURCE: Memory limit exceeded.', file=sys.stderr)
        return 3
    except (ValueError, OSError, FileNotFoundError) as exc:
        print(f'VALIDATION: {exc}', file=sys.stderr)
        return 2
    except Exception:
        print('Unexpected conversion error.', file=sys.stderr)
        return 1


if __name__ == '__main__':
    sys.exit(main())
