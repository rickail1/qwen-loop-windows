"""Prepare text and OCR pages while reusing Strata's validated local PDF code."""
import contextlib
import json
from pathlib import Path
import sys
import time

ROOT = Path(__file__).resolve().parents[2]
PARSER_DIR = ROOT / "strata" / "control-0.2.29" / "serve" / "server_parts"
sys.path[:0] = [str(PARSER_DIR), str(PARSER_DIR / "pdf-deps")]
import local_pdf
import pymupdf


def emit(**event):
    print(json.dumps(event, ensure_ascii=True), flush=True)


def prepare(directory,mode):
    local_pdf.DEADLINE = time.monotonic() + 120
    with pymupdf.open(directory / "input.pdf") as pdf:
        if pdf.needs_pass:
            raise ValueError("PDF 有打开密码，请先解锁。")
        plans = local_pdf.text_plan(pdf)
        ocr = [idx for idx, value in enumerate(plans) if value is None]
        engine = local_pdf.ocr_engine(mode)
        detail = f"{engine}，保留可直接提取的文字。" if mode == "native" else f"{engine} 处理 {len(ocr)} 页。"
        emit(message=f"共 {len(pdf)} 页。Jan 原生取字 {len(plans)-len(ocr)} 页，{detail}",
             pages=len(pdf), ocr=[i + 1 for i in ocr])
        pages = {}
        for idx, value in enumerate(plans):
            number = idx + 1
            pages[number] = {"page":number}
            if value is not None:
                filename = f"page-{number}.pdf"
                with pymupdf.open() as one:
                    one.insert_pdf(pdf, from_page=idx, to_page=idx, links=False)
                    one.save(directory / filename, garbage=3, deflate=True)
                pages[number].update(mode="native", path=str(directory / filename), fallback=value)
        if ocr and mode != "native":
            emit(message=f"正在启动本机 {engine}，扫描页可能比原生取字慢。")
            try:
                with open(directory / "ocr.log", "a", encoding="utf-8") as log:
                    with contextlib.closing(local_pdf.ocr_pages(pdf, ocr, mode)) as results:
                        while True:
                            try:
                                with contextlib.redirect_stdout(log):
                                    idx, text = next(results)
                            except StopIteration:
                                break
                            pages[idx+1].update(mode="ocr", text=text)
                            emit(message=f"{engine} 已完成第 {idx+1} 页。")
            except Exception:
                emit(message="OCR 提前停止，保留已识别的页并标明未完成页。")
        for idx in ocr:
            result = pages[idx+1]
            if not result.get("text"):
                text = pdf[idx].get_text().strip()
                result.update(mode="partial" if text else "missing", text=text)
        emit(done=True, total=len(pdf), ocrEngine=engine, pages=list(pages.values()),
             omitted=list(range(len(plans)+1, len(pdf)+1)))


if __name__ == "__main__":
    try:
        prepare(Path(sys.argv[1]),sys.argv[2] if len(sys.argv)>2 else local_pdf.pdf_mode())
    except (ValueError, pymupdf.FileDataError) as error:
        emit(error=str(error))
    except Exception:
        emit(error="本机 PDF 逐页检查失败。")
