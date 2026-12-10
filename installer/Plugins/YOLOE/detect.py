"""Run official YOLOE detection in a short-lived, local CPU process."""
import base64
import binascii
from collections import Counter
from io import BytesIO
import json
import os
from pathlib import Path
import sys
import time

ROOT = Path(__file__).resolve().parent
MODELS = ROOT / 'models'
MAX_IMAGE = 20 * 1024**2
MAX_BODY = 56 * 1024**2
os.environ['YOLO_CONFIG_DIR'] = str(ROOT / 'config')
os.environ['YOLO_AUTOINSTALL'] = 'false'
os.environ['YOLO_OFFLINE'] = 'true'
os.environ['YOLO_VERBOSE'] = 'false'
os.environ.setdefault('OMP_NUM_THREADS', '4')


def open_photo(encoded):
    from PIL import Image, ImageOps, UnidentifiedImageError

    if not isinstance(encoded, str) or not encoded or len(encoded) > ((MAX_IMAGE + 2) // 3) * 4:
        raise ValueError('图片文件不能为空或超过 20 MiB。')
    try:
        data = base64.b64decode(encoded, validate=True)
        if len(data) > MAX_IMAGE:
            raise ValueError('图片不能超过 20 MiB。')
        with Image.open(BytesIO(data), formats=['JPEG', 'PNG', 'WEBP']) as image:
            if image.width * image.height > 64_000_000:
                raise ValueError('图片分辨率过高，请缩小后再上传。')
            photo = ImageOps.exif_transpose(image).convert('RGB')
    except (binascii.Error, Image.DecompressionBombError, UnidentifiedImageError, OSError) as error:
        raise ValueError('请选择有效的 JPG、PNG 或 WebP。') from error
    photo.thumbnail((1920, 1920))
    return photo


def detect(request):
    started = time.perf_counter()
    if not isinstance(request, dict):
        raise ValueError('图片检测请求无效。')
    mode = request.get('mode')
    if mode not in ('automatic', 'labels', 'reference'):
        raise ValueError('未指定有效的检测方式。')
    labels = request.get('labels', [])
    if not isinstance(labels, list) or len(labels) > 8 or any(
        not isinstance(label, str) or not 0 < len(label.strip()) <= 64 for label in labels
    ):
        raise ValueError('目标类别格式无效。')
    if mode == 'labels' and not labels:
        raise ValueError('请说明要找什么物体。')
    photo = open_photo(request.get('image'))
    example = open_photo(request.get('reference')) if mode == 'reference' else None
    suffix = '-pf' if mode == 'automatic' else ''
    weights = MODELS / f'yoloe-26s-seg{suffix}.pt'
    if not weights.is_file() or (mode == 'labels' and not (MODELS / 'mobileclip2_b.ts').is_file()):
        raise RuntimeError('本机 YOLOE 权重未安装完整。')

    import numpy as np
    from PIL import Image
    import psutil
    import torch
    from ultralytics import YOLOE

    torch.set_num_threads(4)
    torch.set_num_interop_threads(1)
    os.chdir(MODELS)  # The official encoder resolves its bundled TorchScript here.
    model = YOLOE(str(weights))
    options = {}
    confidence = 0.25
    if mode == 'labels':
        # Prefer the label that the official detector recognizes for people in street scenes.
        aliases = {'pedestrian': 'person', 'pedestrians': 'person', 'people': 'person'}
        names = [aliases.get(label.strip().lower(), label.strip()) for label in labels]
        model.set_classes(list(dict.fromkeys(names)))
    elif example is not None:
        from ultralytics.models.yolo.yoloe import YOLOEVPSegPredictor

        options.update(
            predictor=YOLOEVPSegPredictor,
            refer_image=np.asarray(example)[:, :, ::-1].copy(),
            visual_prompts={'bboxes': np.array([[1, 1, example.width - 1, example.height - 1]]),
                            'cls': np.array([0])},
        )
        confidence = 0.05  # Ultralytics' recommended baseline for visual prompts.
    result = model.predict(photo, device='cpu', imgsz=640, conf=confidence, max_det=100,
                           verbose=False, **options)[0]
    objects = []
    for label, confidence, box in zip(result.boxes.cls.tolist(), result.boxes.conf.tolist(),
                                     result.boxes.xyxyn.tolist()):
        objects.append({'label': result.names[int(label)], 'confidence': round(confidence, 3),
                        'box': [round(value, 4) for value in box]})
    overlay = Image.fromarray(result.plot(masks=request.get('masks') is True, labels=True)[:, :, ::-1])
    overlay.thumbnail((1250, 1250))
    buffer = BytesIO()
    overlay.save(buffer, format='JPEG', quality=85)
    return {'counts': dict(Counter(item['label'] for item in objects)), 'objects': objects,
            'capped': len(objects) >= 100, 'jpeg': base64.b64encode(buffer.getvalue()).decode('ascii'),
            'device': 'cpu', 'seconds': round(time.perf_counter() - started, 2),
            'peak_mib': round(psutil.Process().memory_info().peak_wset / 1024**2)}


if __name__ == '__main__':
    output_fd = os.dup(sys.stdout.fileno())
    os.dup2(sys.stderr.fileno(), sys.stdout.fileno())
    try:
        data = sys.stdin.buffer.read(MAX_BODY + 1)
        if len(data) > MAX_BODY:
            raise ValueError('目标图和参考图合计过大。')
        response = detect(json.loads(data))
    except ValueError as error:
        response = {'error': str(error)}
    except Exception:
        import traceback
        traceback.print_exc()
        response = {'error': '本机 YOLOE 检测失败。'}
    with os.fdopen(output_fd, 'wb') as output:
        output.write(json.dumps(response, ensure_ascii=False).encode('utf-8'))


