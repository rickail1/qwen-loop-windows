"""Recognize rendered pages with installed local PaddleOCR models."""
import contextlib
import json
import os
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parent
os.environ['PADDLE_PDX_DISABLE_MODEL_SOURCE_CHECK'] = 'True'
os.environ['PADDLE_PDX_CACHE_HOME'] = str(ROOT / 'cache')
os.environ['HF_HUB_OFFLINE'] = '1'
os.environ.setdefault('OMP_NUM_THREADS', '3')


def recognize_pages(images):
    names = ('PP-OCRv6_medium_det', 'PP-OCRv6_medium_rec')
    model_paths = [ROOT / 'models' / name for name in names]
    for model in model_paths:
        if not (model / 'inference.yml').is_file():
            raise RuntimeError(f'Local OCR model is missing: {model.name}')
    from paddleocr import PaddleOCR

    ocr = PaddleOCR(
        device='cpu', cpu_threads=3, enable_mkldnn=False,
        text_detection_model_name=names[0], text_detection_model_dir=str(model_paths[0]),
        text_recognition_model_name=names[1], text_recognition_model_dir=str(model_paths[1]),
        use_doc_orientation_classify=False, use_doc_unwarping=False,
        use_textline_orientation=False, text_det_limit_type='max', text_det_limit_side_len=1800,
    )
    for page, path in images:
        recognized = []
        for item in ocr.predict(path):
            recognized.extend(text.strip() for text in item['rec_texts'] if text.strip())
        yield page, '\n'.join(recognized)


def recognize(images):
    return {page:text for page,text in recognize_pages(images.items()) if text}


if __name__ == '__main__':
    images = json.load(sys.stdin)
    with contextlib.redirect_stdout(sys.stderr):
        results = recognize(images)
    sys.stdout.buffer.write(json.dumps(results, ensure_ascii=False).encode('utf-8'))

