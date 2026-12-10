import os
from pathlib import Path
from tempfile import NamedTemporaryFile


def prepare_picture_requests(root):
    """Choose the supported single-pass mode for image turns on the pinned engine."""
    server = root / "strata/control-0.2.29/serve/server.py"
    original = server.read_text(encoding="utf-8")
    anchor = "        if self.loop_direct_t1 and not thinking and not req_explicit_loop_passes:"
    branch = (
        '        if self.q4s and getattr(self.embeddings, "hy4", None) and '
        'int((self.engine.info or {}).get("loop_passes") or 0) >= 2:\n'
        '            sampling = {**(sampling or {}), "loop_passes": 1}\n'
    )
    if branch in original:
        return
    if original.count(anchor) != 1:
        raise ValueError("Cannot identify the picture request path in Strata 0.2.29")
    with NamedTemporaryFile(dir=server.parent, delete=False) as staged:
        path = Path(staged.name)
    try:
        path.write_text(original.replace(anchor, branch + anchor), encoding="utf-8")
        os.replace(path, server)
    finally:
        path.unlink(missing_ok=True)
