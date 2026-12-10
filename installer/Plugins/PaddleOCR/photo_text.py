"""Recognize attachment text with the installed local PaddleOCR pipeline."""
import json
import os
from pathlib import Path
import sys
import tempfile
import time

MAX_BYTES = 20 * 1024**2
MAX_PIXELS = 64_000_000
MAX_CHARS = 60_000
FORMATS = {'JPEG', 'PNG', 'WEBP'}


def recognize_layout(source, worker):
    from contextlib import closing

    sys.path.insert(0, str(worker.parent))
    from local_pdf import pipeline

    parser = pipeline()
    with closing(parser.predict_iter(str(source))) as pages:
        return '\n\n'.join(page.markdown['markdown_texts'] for page in pages)


def extract(data, layout_worker=None):
    started = time.perf_counter()
    import psutil
    from io import BytesIO
    from PIL import Image, ImageOps, UnidentifiedImageError
    from paddle_v6_pages import recognize

    if not 0 < len(data) <= MAX_BYTES:
        raise ValueError('图片文件不能为空或超过 20 MiB。')
    try:
        with Image.open(BytesIO(data), formats=sorted(FORMATS)) as image:
            if image.width * image.height > MAX_PIXELS:
                raise ValueError('图片分辨率过高，请缩小后再上传。')
            # Honor a phone's EXIF rotation before OCR sees the pixels.
            upright = ImageOps.exif_transpose(image).convert('RGBA')
    except (Image.DecompressionBombError, UnidentifiedImageError, OSError) as error:
        raise ValueError('无法读取图片，请上传有效的 JPG、PNG 或 WebP。') from error

    upright.thumbnail((3200, 3200))
    normalized = Image.new('RGB', upright.size, 'white')
    normalized.paste(upright, mask=upright.getchannel('A'))
    with tempfile.TemporaryDirectory(prefix='strata-photo-') as scratch:
        source = Path(scratch) / 'photo.png'
        normalized.save(source)
        text = (recognize_layout(source, layout_worker) if layout_worker else
                recognize({'photo': str(source)}).get('photo', ''))
        text = text.replace('\x00', '').strip()
    if not text:
        raise ValueError('这张图片里没有识别到文字。请试试拍得更清楚、光线更均匀的照片。')
    return {'text': text[:MAX_CHARS], 'text_limit': MAX_CHARS if len(text) > MAX_CHARS else None,
            'device': 'cpu', 'seconds': round(time.perf_counter() - started, 2),
            'peak_mib': round(psutil.Process().memory_info().peak_wset / 1024**2)}


if __name__ == '__main__':
    # The OCR runtime can print native logs. Keep stdout available for JSON only.
    output_fd = os.dup(sys.stdout.fileno())
    os.dup2(sys.stderr.fileno(), sys.stdout.fileno())
    try:
        result = extract(sys.stdin.buffer.read(MAX_BYTES + 1), Path(sys.argv[1]) if len(sys.argv) > 1 else None)
    except ValueError as error:
        result = {'error': str(error)}
    except Exception:
        import traceback
        traceback.print_exc()
        result = {'error': '本机 PaddleOCR 识别失败。'}
    with os.fdopen(output_fd, 'wb') as output:
        output.write(json.dumps(result, ensure_ascii=False).encode('utf-8'))

