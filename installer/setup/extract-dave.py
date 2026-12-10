"""Extract the two verified model files selected from DAVE's upstream archive."""

import hashlib
import json
import os
from pathlib import Path
import shutil
import sys
from zipfile import ZipFile


archive_path = Path(sys.argv[1])
target = Path(sys.argv[2])
manifest = json.loads(Path(__file__).with_name("public-dependencies.json").read_text(encoding="utf-8"))
target.mkdir(parents=True, exist_ok=True)

with ZipFile(archive_path) as archive:
    for record in manifest["dave"]["weights"]:
        name = record["file"]
        entry = archive.getinfo(name)
        if entry.file_size != record["bytes"]:
            raise ValueError(f"Unexpected file length for {name}")
        final = target / name
        partial = final.with_suffix(".part")
        with archive.open(entry) as source, partial.open("wb") as output:
            shutil.copyfileobj(source, output, length=1024 * 1024)
        with partial.open("rb") as source:
            actual = hashlib.file_digest(source, "sha256").hexdigest()
        if actual != record["sha256"]:
            partial.unlink()
            raise ValueError(f"Unexpected SHA-256 for {name}")
        os.replace(partial, final)
