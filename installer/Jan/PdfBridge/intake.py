"""Read one bounded frame using the bundled decoder and Strata's format declaration."""
import ast
import base64
import io
import json
import sys
from pathlib import Path

from PIL import Image, ImageOps, UnidentifiedImageError


def inspect():
    source = Path(sys.executable).parent.parent / "serve/server_parts/base.py"
    formats = next(ast.literal_eval(node.value) for node in ast.parse(source.read_text("utf-8-sig")).body
                   if isinstance(node, ast.Assign) and any(getattr(t, "id", "") == "PICTURE_FORMATS" for t in node.targets))
    data = sys.stdin.buffer.read()
    try:
        with Image.open(io.BytesIO(data), formats=formats) as im:
            kind = im.format
            if im.width * im.height > 24_000_000 or max(im.size) > 16384:
                return dict(reason="超过图像解码尺寸限制")
            im.load()
            multiple = getattr(im, "is_animated", False)
            if kind in ("PNG", "JPEG") and not multiple and im.getexif().get(274, 1) == 1:
                return dict(kind=kind, mime=Image.MIME[kind], note="原图，静态单帧")
            out = io.BytesIO()
            ImageOps.exif_transpose(im).convert("RGBA").save(out, "PNG")
            if out.tell() > 20 * 1024**2:
                return dict(reason="视觉副本超过 20 MiB")
            return dict(kind=kind, mime="image/png", preview=base64.b64encode(out.getvalue()).decode(),
                        note="PNG 转换副本，" + ("仅第 1 帧或第 1 页，其余未读" if multiple else "单帧"))
    except UnidentifiedImageError:
        return dict(reason="无法识别为支持的图片，可能格式不支持或文件损坏", unknown=True)
    except (ValueError, OSError, SyntaxError, Image.DecompressionBombError):
        return dict(reason="图片解码失败或超过安全限制")


print(json.dumps(inspect()))
