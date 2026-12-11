"""Optional advanced image formats, compression and recommendations.

This module leaves the proven converter in app.converter unchanged.
"""
from pathlib import Path
from io import BytesIO
import os
import tempfile

from PIL import Image, UnidentifiedImageError, features
from app.converter import MAX_IMAGE_PIXELS, convert_image, get_unique_path

IMAGE_INPUTS = {'.jpg', '.jpeg', '.png', '.webp', '.avif', '.heic', '.heif'}
OUTPUTS = {'JPG': 'JPEG', 'JPEG': 'JPEG', 'PNG': 'PNG', 'WEBP': 'WEBP', 'PDF': 'PDF', 'AVIF': 'AVIF'}

try:
    from pillow_heif import register_heif_opener
    register_heif_opener()
    HEIC_AVAILABLE = True
except ImportError:
    HEIC_AVAILABLE = False


def recommended_format(goal, input_suffix):
    """Return an explainable recommendation, not a claim about guaranteed size."""
    choices = {
        'small': ('WEBP', 'WebP often balances visual quality and file size well.'),
        'quality': ('PNG', 'PNG preserves decoded pixels without further lossy compression.'),
        'transparency': ('PNG', 'PNG supports transparent backgrounds.'),
        'document': ('PDF', 'PDF is convenient for sharing an image as a document.'),
    }
    if input_suffix.lower() == '.pdf':
        return ('PNG', 'PDF pages can be exported as PNG images.')
    return choices.get(goal, choices['small'])


def _publish_bytes(destination, data):
    """Atomically expose a completed file without overwriting another output."""
    dest = Path(destination)
    temp = None
    try:
        with tempfile.NamedTemporaryFile(dir=dest.parent, suffix=dest.suffix, delete=False) as f:
            temp = Path(f.name)
            f.write(data)
        # Works within the same filesystem; rejects pre-existing filenames.
        candidate = dest
        counter = 1
        while True:
            try:
                os.link(temp, candidate)
                return candidate
            except FileExistsError:
                candidate = dest.with_name(f'{dest.stem}_{counter}{dest.suffix}')
                counter += 1
    finally:
        if temp is not None:
            temp.unlink(missing_ok=True)


def convert_advanced(input_path, output_format, quality=82, target_kb=None):
    """Convert with optional quality/size control; fallback to legacy behavior."""
    src = Path(input_path)
    output_format = output_format.upper().strip()
    if not src.is_file():
        raise FileNotFoundError('Input file not found.')
    if src.suffix.lower() not in IMAGE_INPUTS:
        raise ValueError('Unsupported input image format.')
    if output_format not in OUTPUTS:
        raise ValueError('Unsupported output format.')
    if src.suffix.lower() in {'.heic', '.heif'} and not HEIC_AVAILABLE:
        raise ValueError('HEIC support needs pillow-heif installed.')
    if not isinstance(quality, int) or not 20 <= quality <= 95:
        raise ValueError('Quality must be between 20 and 95.')
    if target_kb is not None and (not isinstance(target_kb, int) or not 30 <= target_kb <= 10000):
        raise ValueError('Target size must be between 30 and 10000 KB.')
    if target_kb is not None and output_format not in {'JPG', 'JPEG', 'WEBP', 'AVIF'}:
        raise ValueError('Target size is supported for JPG, WEBP and AVIF only.')

    if src.suffix.lower() in {'.jpg', '.jpeg', '.png', '.webp'} and output_format != 'AVIF' and quality == 82 and target_kb is None:
        return convert_image(src, output_format)

    suffix = '.jpg' if output_format in ('JPG', 'JPEG') else '.' + output_format.lower()
    with Image.open(src) as opened:
        if opened.width * opened.height > MAX_IMAGE_PIXELS:
            raise ValueError('Image exceeds 20 million pixels.')
        opened.load()
        if output_format in ('JPG', 'JPEG', 'PDF'):
            rgba = opened.convert('RGBA')
            image = Image.new('RGB', rgba.size, 'white')
            image.paste(rgba, mask=rgba.getchannel('A'))
        elif output_format == 'PNG':
            image = opened.convert('RGBA') if 'A' in opened.getbands() else opened.convert('RGB')
        else:
            image = opened.convert('RGBA') if 'A' in opened.getbands() else opened.convert('RGB')

        def encoded(q):
            buffer = BytesIO()
            opts = {'format': OUTPUTS[output_format]}
            if output_format in {'JPG', 'JPEG', 'WEBP', 'AVIF'}:
                opts['quality'] = q
            if output_format == 'PNG':
                opts['optimize'] = True
            image.save(buffer, **opts)
            return buffer.getvalue()

        try:
            data = encoded(quality)
            if target_kb is not None and len(data) > target_kb * 1024:
                low, high = 20, quality
                candidate = None
                for _ in range(7):
                    if low > high:
                        break
                    mid = (low + high) // 2
                    trial = encoded(mid)
                    if len(trial) <= target_kb * 1024:
                        candidate = trial
                        low = mid + 1
                    else:
                        high = mid - 1
                data = candidate if candidate is not None else encoded(20)
        except (OSError, ValueError, KeyError) as exc:
            raise ValueError(f'Could not encode {output_format}: {exc}') from exc

    return _publish_bytes(src.with_suffix(suffix), data)
