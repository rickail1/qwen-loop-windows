"""Adapt PaddleOCR's local PP-StructureV3 PDF output to Strata attachments."""
from collections import Counter
from contextlib import closing
import json
import os
from pathlib import Path
import sys
import tempfile
import time
import unicodedata

ROOT = Path(__file__).resolve().parent
sys.path.insert(0,str(ROOT.parents[1]))
from serve.tool_policy import plugin_directory

PADDLE_ROOT = plugin_directory("paddleocr","Plugins/PaddleOCR")
CACHE = PADDLE_ROOT / 'cache'
MODEL_NAMES = (
    'PP-DocLayout_plus-L', 'PP-DocBlockLayout', 'PP-LCNet_x1_0_doc_ori',
    'PP-LCNet_x1_0_textline_ori', 'PP-LCNet_x1_0_table_cls',
    'PP-FormulaNet_plus-L',
    'SLANeXt_wired', 'SLANet_plus', 'RT-DETR-L_wired_table_cell_det',
    'RT-DETR-L_wireless_table_cell_det',
)
MAX_BYTES = 20 * 1024**2
MAX_PAGES = 100
MAX_CHARS = 60_000
OCR_ENGINE = 'PaddleOCR PP-StructureV3'
DEADLINE = time.monotonic() + 72


def pipeline():
    models = CACHE / 'official_models'
    detection = PADDLE_ROOT / 'models' / 'PP-OCRv6_medium_det'
    recognition = PADDLE_ROOT / 'models' / 'PP-OCRv6_medium_rec'
    required = [*(models / name for name in MODEL_NAMES), detection, recognition]
    if any(not (model / 'inference.yml').is_file() for model in required):
        raise RuntimeError('本机 Paddle PDF 版面或 V6 OCR 模型未安装完整。')
    os.environ['PADDLE_PDX_CACHE_HOME'] = str(CACHE)
    os.environ['PADDLE_PDX_DISABLE_MODEL_SOURCE_CHECK'] = 'True'
    os.environ['HF_HUB_OFFLINE'] = '1'
    os.environ.setdefault('OMP_NUM_THREADS', '4')
    sys.path.insert(0, str(PADDLE_ROOT / 'runtime' / 'Lib' / 'site-packages'))
    from paddleocr import PPStructureV3
    from paddlex.inference import load_pipeline_config

    config = load_pipeline_config('PP-StructureV3')
    # Stream one page at a time so attachments can stop at the text/time limit.
    config['batch_size'] = 1
    return PPStructureV3(
        paddlex_config=config, device='cpu', cpu_threads=4, enable_mkldnn=True,
        use_doc_orientation_classify=True, use_doc_unwarping=False,
        text_detection_model_name='PP-OCRv6_medium_det',
        text_detection_model_dir=str(detection),
        text_recognition_model_name='PP-OCRv6_medium_rec',
        text_recognition_model_dir=str(recognition),
    )


def small_margin_image(page, bbox):
    import pymupdf

    rect = pymupdf.Rect(bbox) * page.rotation_matrix
    visible = rect & page.rect
    width, height = page.rect.width, page.rect.height
    if visible.is_empty:
        return False
    return (
        visible.get_area() <= page.rect.get_area() * 0.005
        and visible.width <= width * 0.12 and visible.height <= height * 0.12
        and (
            visible.x1 <= width * 0.09 or visible.x0 >= width * 0.91
            or visible.y1 <= height * 0.09 or visible.y0 >= height * 0.91
        )
    )


def margin_key(image):
    return image['digest'], tuple(round(value, 1) for value in image['bbox'])


def text_plan(pdf):
    plans = []
    margin_images = Counter()
    for index in range(min(len(pdf), MAX_PAGES)):
        page = pdf[index]
        text = page.get_text().replace('\x00', '').strip()
        visible = [char for char in text if not char.isspace()]
        damaged = sum(char == '\ufffd' or unicodedata.category(char) == 'Co' for char in visible)
        if not any(char.isalnum() for char in visible) or damaged * 20 > len(visible):
            plans.append((None, ()))
            continue
        images = page.get_image_info()
        if any(not small_margin_image(page, image['bbox']) for image in images):
            plans.append((None, ()))
            continue

        # Keep table cells together when an actual ruled table is detected.
        paths = page.get_drawings()
        if paths and page.find_tables(strategy='lines_strict', paths=paths).tables:
            plans.append((None, ()))
            continue

        # Only disregard repeated small assets printed in the same page margin.
        keys = {margin_key(image) for image in page.get_image_info(hashes=True)} if images else ()
        margin_images.update(keys)
        plans.append((text, keys))
    return [None if any(margin_images[key] < 2 for key in keys) else text
            for text, keys in plans]


def pdf_mode():
    sys.path.insert(0,str(ROOT.parents[1]))
    from serve.tool_policy import disabled_tools

    disabled = disabled_tools()
    return "native" if "paddleocr" in disabled else "text" if "pp-structure" in disabled else "layout"


def ocr_engine(mode):
    return {
        "layout":OCR_ENGINE,
        "text":"PaddleOCR PP-OCRv6 Medium",
        "native":"OCR 已停用",
    }[mode]


def medium_pages(pdf, indices):
    import pymupdf

    sys.path[:0] = [str(PADDLE_ROOT),str(PADDLE_ROOT / "runtime" / "Lib" / "site-packages")]
    from paddle_v6_pages import recognize_pages

    with tempfile.TemporaryDirectory(prefix="strata-ocr-") as scratch:
        def images():
            image = Path(scratch) / "page.png"
            for index in indices:
                if time.monotonic() >= DEADLINE:
                    raise RuntimeError("本机 OCR 已达到本次处理时限。")
                page = pdf[index]
                scale = min(2.5,1800/max(page.rect.width,page.rect.height))
                page.get_pixmap(matrix=pymupdf.Matrix(scale,scale),alpha=False).save(image)
                yield index,str(image)
        yield from recognize_pages(images())


def ocr_pages(pdf, indices, mode="layout"):
    if mode == "native" or not indices:
        return
    sys.path.insert(0,str(ROOT.parents[1]))
    from serve.tool_policy import tool_activity

    with tool_activity("paddleocr" if mode == "text" else "pp-structure"):
        yield from _run_ocr_pages(pdf,indices,mode)


def _run_ocr_pages(pdf, indices, mode):
    if mode == "text":
        yield from medium_pages(pdf,indices)
        return
    import pymupdf

    with tempfile.TemporaryDirectory(prefix='strata-pdf-') as scratch:
        source = Path(scratch) / 'attachment.pdf'
        with pymupdf.open() as subset:
            for index in indices:
                subset.insert_pdf(pdf, from_page=index, to_page=index, links=False)
            subset.save(str(source))
        parser = pipeline()
        last_page_time = time.monotonic()
        with closing(parser.predict_iter(str(source))) as results:
            for expected, result in enumerate(results):
                if 'error' in result or result['page_index'] != expected or expected >= len(indices):
                    raise RuntimeError('Paddle 未能按顺序解析 PDF 页面。')
                yield indices[expected], result.markdown['markdown_texts'].strip()
                if expected + 1 == len(indices):
                    return
                now = time.monotonic()
                if now + max(5, now - last_page_time) >= DEADLINE:
                    raise RuntimeError(f'本地 PDF 解析耗时较长，本次处理到第 {indices[expected] + 1} 页。请按页拆分后重试。')
                last_page_time = now
        raise RuntimeError('Paddle 没有返回全部需要识别的 PDF 页面。')


def collect(pdf, plan):
    sections, included, recognized, missing = [], [], [], []
    length = 0
    text_limited = False
    mode = pdf_mode()
    with closing(ocr_pages(pdf, [index for index, text in enumerate(plan) if text is None],mode)) as parsed:
        for index, text in enumerate(plan):
            number = index + 1
            if text is None and mode == "native":
                text = pdf[index].get_text().replace('\x00','').strip()
            needs_ocr = text is None
            if needs_ocr:
                parsed_index, text = next(parsed)
                if parsed_index != index:
                    raise RuntimeError('Paddle 返回的 PDF 页码不匹配。')
            if not text:
                missing.append(number)
                continue

            section = f'[第 {number} 页]\n{text}'
            remaining = MAX_CHARS - length
            if len(section) > remaining:
                text_limited = True
                if remaining < 100:
                    break
                section = section[:remaining] + '\n[本页文字已截断]'
            sections.append(section)
            included.append(number)
            if needs_ocr:
                recognized.append(number)
            if text_limited:
                break
            length += len(section) + 2
    if not included:
        detail = '本地 OCR 已停用。' if mode == "native" else '本地 OCR 未识别出可用文字。'
        raise ValueError('这份 PDF 没有可提取的文字。' + detail)
    return {
        'text': '\n\n'.join(sections), 'pages': len(pdf), 'included': included,
        'ocr_pages': recognized, 'ocr_engines': dict.fromkeys(map(str, recognized), ocr_engine(mode)),
        'missing': missing, 'truncated': len(pdf) > MAX_PAGES or text_limited,
        'page_limit': MAX_PAGES if len(pdf) > MAX_PAGES else None,
        'text_limit': MAX_CHARS if text_limited else None,
    }


def extract(data):
    sys.path.insert(0, str(ROOT / 'pdf-deps'))
    import pymupdf

    if not data or len(data) > MAX_BYTES or not data.startswith(b'%PDF-'):
        raise ValueError('请选择有效的 PDF 文件，大小不能超过 20 MiB。')
    try:
        with pymupdf.open(stream=data, filetype='pdf') as pdf:
            if pdf.needs_pass:
                raise ValueError('PDF 有打开密码，请先另存为已解锁的副本后再上传。')
            return collect(pdf, text_plan(pdf))
    except pymupdf.FileDataError as error:
        raise ValueError('无法打开 PDF，文件可能损坏。') from error


if __name__ == '__main__':
    # Paddle's native runtime can write to stdout. Reserve that pipe for JSON.
    output_fd = os.dup(sys.stdout.fileno())
    os.dup2(sys.stderr.fileno(), sys.stdout.fileno())
    try:
        result = extract(sys.stdin.buffer.read(MAX_BYTES + 1))
    except (ValueError, RuntimeError) as error:
        result = {'error': str(error)}
    except Exception:
        import traceback
        traceback.print_exc()
        result = {'error': '本机 Paddle PDF 解析失败。'}
    with os.fdopen(output_fd, 'wb') as output:
        output.write(json.dumps(result, ensure_ascii=False).encode('utf-8'))
