"""JSON worker for the official DAVE zero-shot checkpoints."""

import base64
import io
import json
import math
import os
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parent
sys.path[:0] = [str(ROOT / "deps"), str(ROOT / "upstream")]
os.environ.setdefault("OMP_NUM_THREADS", "4")


def decode_image(encoded):
    from PIL import Image, ImageOps

    raw = base64.b64decode(encoded, validate=True)
    if len(raw) > 20 * 1024**2:
        raise ValueError("Image exceeds 20 MiB")
    with Image.open(io.BytesIO(raw), formats=["JPEG", "PNG", "WEBP"]) as image:
        if image.width * image.height > 64_000_000:
            raise ValueError("Image dimensions exceed the local limit")
        return ImageOps.exif_transpose(image).convert("RGB")


def count(photo, examples=None):
    import torch
    from torch.nn import functional as F
    from torchvision import transforms as T
    from models import dave
    from utils.arg_parser import get_argparser

    # Pinned DAVE reshapes every in1d result to the input shape. NumPy 2.4
    # removed in1d. This process runs one job and exits.
    if not hasattr(dave.np, "in1d"):
        dave.np.in1d = dave.np.isin
    torch.set_num_threads(4)
    torch.set_num_interop_threads(1)
    mode = ["--use_query_pos_emb","--pre_norm"] if examples else ["--zero_shot"]
    args = get_argparser().parse_args([
        "--skip_train", "--backbone", "resnet50",
        "--use_objectness", "--use_appearance", *mode,
    ])
    # The complete official checkpoint already contains the trained backbone.
    # Avoid torchvision's bootstrap download when constructing its shape.
    backbone = dave.Backbone

    def offline_backbone(*values, **options):
        options.update(pretrained=False, swav=False)
        return backbone(*values, **options)

    dave.Backbone = offline_backbone
    model = dave.build_model(args)
    model.eval()
    weights = ROOT / "weights"
    file = "DAVE_3_shot.pth" if examples else "DAVE_0_shot.pth"
    base = torch.load(weights / file, map_location="cpu", weights_only=True)["model"]
    verify = torch.load(weights / "verification.pth", map_location="cpu", weights_only=True)["model"]
    state = {name.removeprefix("module."): value for name, value in base.items()}
    state.update({name.removeprefix("module."): value for name, value in verify.items()
                  if name.removeprefix("module.").startswith("feat_comp.")})
    missing, _ = model.load_state_dict(state, strict=False)
    if missing:
        raise ValueError("Checkpoint is missing model parameters: " + ", ".join(missing[:5]))

    size = args.image_size
    image = T.Compose([T.ToTensor(), T.Resize((size,size), antialias=True),
                       T.Normalize([.485,.456,.406],[.229,.224,.225])])(photo)[None]
    exemplars = torch.tensor([examples],dtype=torch.float32)*size if examples else torch.zeros((1,3,4))
    with torch.inference_mode():
        density, _, _, detected = model(image, bboxes=exemplars)
        boxes = detected.box
        scale_x = scale_y = 1.0
        if len(boxes) and not examples:
            # The upstream zero-shot demo adapts scale from the first boxes.
            wh = (boxes[:,2:]-boxes[:,:2]).mean(0).tolist()
            target = [min(1.,50/max(side,1.)) for side in wh]
            if min(target) == 1:
                target = [min(1.9,max(1.,11/max(side,1.))) for side in wh]
            w, h = [max(32, int(size * scale)//8*8) for scale in target]
            if (w,h) != (size,size):
                second = T.Resize((h,w),antialias=True)(image)
                second = F.pad(second,(0,max(size-w,0),0,max(size-h,0)))
                density, _, _, detected = model(second,bboxes=exemplars)
                boxes = detected.box
                scale_x, scale_y = w/size,h/size
        density_count = float(density.sum())
    objects = []
    for x1,y1,x2,y2 in boxes.tolist():
        bounds = [x1/(size*scale_x),y1/(size*scale_y),x2/(size*scale_x),y2/(size*scale_y)]
        if (x1+x2)/2 < size*scale_x and (y1+y2)/2 < size*scale_y:
            objects.append({"label":"重复目标","box":[round(min(1.,max(0.,v)),4) for v in bounds]})
    return objects, round(density_count, 1) if math.isfinite(density_count) else None


def annotate(photo, objects):
    from PIL import ImageDraw, ImageFont

    overlay = photo.copy()
    overlay.thumbnail((1250,1250))
    draw = ImageDraw.Draw(overlay)
    font = ImageFont.load_default(size=15)
    for i, obj in enumerate(objects[:100],1):
        box = [round(v * overlay.size[axis % 2]) for axis,v in enumerate(obj["box"])]
        draw.rectangle(box,outline="#f37026",width=2)
        draw.text((box[0],box[1]),str(i),fill="white",stroke_fill="black",stroke_width=2,font=font)
    buffer = io.BytesIO()
    overlay.save(buffer,format="JPEG",quality=87)
    return base64.b64encode(buffer.getvalue()).decode("ascii")


def main(request):
    photo = decode_image(request["image"])
    examples = request.get("examples")
    if examples and (not isinstance(examples,list) or len(examples)!=3 or any(
        not isinstance(box,list) or len(box)!=4 or
        any(not isinstance(value,(float,int)) or not 0<=value<=1 for value in box) or
        box[0]>=box[2] or box[1]>=box[3] for box in examples
    )):
        raise ValueError("Expected three normalized exemplar boxes")
    objects, density = count(photo,examples)
    return {"counts":{"重复目标":len(objects)},"objects":objects[:100],
            "densityEstimate":density,"mode":"examples" if examples else "zero-shot",
            "capped":len(objects)>100,
            "jpeg":annotate(photo,objects)}


if __name__ == "__main__":
    out = os.dup(sys.stdout.fileno())
    os.dup2(sys.stderr.fileno(),sys.stdout.fileno())
    try:
        result = main(json.loads(sys.stdin.buffer.read(28*1024**2)))
    except Exception:
        import traceback
        traceback.print_exc()
        result = {"error":"本机 DAVE 计数失败。"}
    with os.fdopen(out,"wb") as stream:
        stream.write(json.dumps(result,ensure_ascii=False).encode("utf-8"))
