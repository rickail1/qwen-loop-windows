"""Single offline job. Read JSON over stdin. Write PNG to a new file."""
import base64
import gc
import io
import json
import os
from pathlib import Path
import secrets
import sys

os.environ.update(HF_HUB_OFFLINE="1", TRANSFORMERS_OFFLINE="1")
sys.path.insert(0, str(Path(__file__).resolve().parent / "ComfyUI-0.39.0"))
import numpy as np
import torch
from PIL import Image, ImageOps
import nodes
from comfy import model_management as mm
from comfy_extras.nodes_qwen import TextEncodeQwenImage21, QwenImage21Cache


def release():
    mm.unload_all_models()
    gc.collect()
    mm.soft_empty_cache()


@torch.inference_mode()
def render(job):
    refs = {}
    if job.get("image"):
        with Image.open(io.BytesIO(base64.b64decode(job["image"], validate=True)),
                        formats=("PNG", "JPEG", "WEBP")) as pic:
            if pic.width * pic.height > 24000000 or max(pic.size) > min(pic.size)*4:
                raise ValueError("Image too large or too narrow")
            rgb = ImageOps.exif_transpose(pic).convert("RGBA")
            refs["image_1"] = torch.from_numpy(np.array(rgb)).float().div_(255).unsqueeze(0)
    print("encode", flush=True)
    vae, = nodes.VAELoader().load_vae("qwen_image_2.1_vae_bf16.safetensors")
    clip, = nodes.CLIPLoader().load_clip("qwen3vl_8b_int8_convrot.safetensors", "qwen_image")
    pos, neg, latent = TextEncodeQwenImage21.execute(clip, job["prompt"], " ", vae, 1024, refs).result
    if not refs:
        w, h = {"square": (1024,1024), "wide": (1344,768), "tall": (768,1344)}[job["size"]]
        latent["samples"] = torch.zeros((1,64,h//16,w//16))
    del clip
    release()
    print("sample", flush=True)
    model, = nodes.UNETLoader().load_unet("qwen-image-2.1-step90000-FP8-comfy.safetensors","default")
    model, = QwenImage21Cache.execute(model,"auto","default").result
    samples, = nodes.common_ksampler(model, secrets.randbits(63), 35, 5.0, "er_sde", "simple", pos, neg, latent)
    del model, pos, neg
    release()
    print("decode", flush=True)
    pixels = nodes.VAEDecode().decode(vae, samples)[0][0]
    return Image.fromarray(pixels.clamp(0,1).mul(255).byte().cpu().numpy())


if __name__ == "__main__":
    image = render(json.load(sys.stdin.buffer))
    with open(sys.argv[1], "xb") as output:
        image.save(output, format="PNG")
    print("peak_MiB", torch.cuda.max_memory_allocated()//1048576)
