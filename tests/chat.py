import base64
import io
import json
import os
import secrets
import sys
from pathlib import Path

import requests
from PIL import Image

url = "http://127.0.0.1:" + sys.argv[1]
h = requests.get(url + "/health").json()
assert h["max_context"] == int(sys.argv[2]) and h["loaded"]
model = requests.get(url + "/jan/v1/models").json()["data"][0]["id"]
print(model, h["max_context"])


def post(path, **data):
    r = requests.post(
        url + "/jan/v1/" + path, json=dict(model=model, **data), timeout=180
    )
    if not r.ok:
        print(r.text[:450])
        r.raise_for_status()
    r.encoding = "utf-8"
    return r


def chat(msg):
    r = post(
        "chat/completions",
        messages=msg,
        stream=True,
        reasoning_effort="none",
        max_tokens=100,
        temperature=0,
    )
    text = "".join(
        json.loads(l[6:])["choices"][0]["delta"].get("content") or ""
        for l in r.text.splitlines()
        if l.startswith("data: {") and json.loads(l[6:]).get("choices")
    )
    print(text[:155])
    return text


def resp(items, **kw):
    r = post(
        "responses",
        input=items,
        reasoning={"effort": "none"},
        max_output_tokens=150,
        **kw,
    )
    o = r.json()["output"]
    return o


def answer(o):
    text = "".join(
        part["text"]
        for item in o
        if item["type"] == "message"
        for part in item["content"]
        if part["type"] == "output_text"
    )
    print("final:", text[-85:])
    return text


def user(x):
    return {"role": "user", "content": x}


if "chat" in sys.argv:
    key = secrets.token_hex(4)
    m = [user("只复述以下暗号 " + key)]
    a = chat(m)
    assert key in a
    assert key in chat(
        m
        + [
            {"role": "assistant", "content": a},
            user("前面我发的暗号是什么？只回复暗号。"),
        ]
    )
if "ref" in sys.argv:
    key = secrets.token_hex(4)
    o = resp([user("回复这一串字符，不要多说 " + key)])
    ref = next(t["id"] for t in o if t["type"] == "message")
    assert key in answer(
        resp(
            [
                user("记住你的答复"),
                {"type": "item_reference", "id": ref},
                user("只输出你刚才回答的字符串，不要解释"),
            ]
        )
    )
if "pic" in sys.argv:
    buf = io.BytesIO()
    Image.new("RGB", (448, 448), "red").save(buf, "PNG")
    assert "红" in chat(
        [
            user(
                [
                    {"type": "text", "text": "图片是什么颜色？只回答中文颜色名称。"},
                    {
                        "type": "image_url",
                        "image_url": {
                            "url": "data:image/png;base64,"
                            + base64.b64encode(buf.getvalue()).decode()
                        },
                    },
                ]
            )
        ]
    )
    print("vision", requests.get(url + "/health").json()["vision_loaded"])
if "tool" in sys.argv:
    t = [
        {
            "type": "function",
            "name": "get_code",
            "description": "Return the current code",
            "parameters": {"type": "object", "properties": {}, "required": []},
        }
    ]
    m = [user("Call get_code once and reply only with its result.")]
    o = resp(m, tools=t)
    f = next(i for i in o if i["type"] == "function_call")
    k = secrets.token_hex(4)
    assert k in answer(
        resp(
            m
            + [
                f,
                {"type": "function_call_output", "call_id": f["call_id"], "output": k},
            ],
            tools=t,
        )
    )
if "pdf" in sys.argv:
    sys.path.insert(
        0,
        str(
            Path(
                "strata/{}/serve/server_parts/pdf-deps".format(
                    os.environ["TEST_CONTROL"]
                )
            ).resolve()
        ),
    )
    import pymupdf

    doc = pymupdf.open()
    doc.new_page().insert_text(
        (40, 50), "QWEN1234 This is the first page of the test document. " * 2
    )
    r = requests.post(
        url + "/attachments/pdf-text",
        headers={
            "Content-Type": "application/pdf",
            "X-Strata-Attachment": "pdf",
            "Origin": url,
        },
        data=doc.tobytes(),
        timeout=90,
    )
    print(r.status_code, r.text[:180])
    assert "QWEN1234" in r.text
print("PASS")
