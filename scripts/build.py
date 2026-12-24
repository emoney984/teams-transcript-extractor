"""Build the importable package: dist/TranscriptExtractor.zip, from src/."""
import json
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SRC, OUT = ROOT / "src", ROOT / "dist" / "TranscriptExtractor.zip"

OUT.parent.mkdir(exist_ok=True)
with zipfile.ZipFile(OUT, "w", zipfile.ZIP_DEFLATED) as archive:
    for path in sorted(SRC.rglob("*.json")):
        data = json.loads(path.read_text(encoding="utf-8"))
        # A fixed timestamp keeps rebuilds identical when src/ has not changed.
        info = zipfile.ZipInfo(path.relative_to(SRC).as_posix(), (2000, 1, 1, 0, 0, 0))
        info.compress_type = zipfile.ZIP_DEFLATED
        archive.writestr(info, json.dumps(data, separators=(",", ":"), ensure_ascii=False))
print("Built", OUT)
