"""Uzbek voice-over for the training videos (Microsoft Edge neural TTS via the edge-tts package).

    python3 scripts/training_video/voice.py TEXTS.json OUT_DIR

TEXTS.json is the list of spoken lines that a test run of record.js (SPEED > 1) collected. Makes one MP3 per
line (cached by hash) and updates OUT_DIR/manifest.json: {text: {"file": "<hash>.mp3", "ms": duration}}.
"""
from __future__ import annotations

import asyncio
import hashlib
import json
import os
import re
import subprocess
import sys
from pathlib import Path

import edge_tts

VOICE = "uz-UZ-MadinaNeural"   # chosen by ear over Sardor: sounds more natural
RATE = "-6%"            # a little slower than default: easier to follow


def fix(text: str) -> str:
    """Proper Uzbek letters for the TTS: o' g' -> oʻ gʻ (U+02BB), the tutuq belgisi in ma'lum -> ʼ (U+02BC).
    With a plain apostrophe the voice misreads these sounds."""
    text = re.sub(r"([oOgG])['’‘`]", lambda m: m.group(1) + "\u02bb", text)
    return re.sub(r"(?<=\w)['’](?=\w)", "\u02bc", text)


def texts_in(path: str) -> list[str]:
    return json.loads(Path(path).read_text(encoding="utf-8"))


def duration_ms(path: Path) -> int:
    r = subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", str(path)],
                       capture_output=True, text=True, check=True)
    return int(float(r.stdout.strip()) * 1000)


async def make(text: str, path: Path) -> None:
    for attempt in range(4):
        try:
            await edge_tts.Communicate(fix(text), VOICE, rate=RATE,
                                      proxy=os.environ.get("HTTPS_PROXY") or None).save(str(path))
            return
        except Exception as e:  # noqa: BLE001 — network hiccups: retry
            if attempt == 3:
                raise RuntimeError(f"ovoz yaratilmadi: {text!r}") from e
            await asyncio.sleep(2 + attempt * 3)


async def main(script: str, out_dir: str) -> None:
    out = Path(out_dir)
    out.mkdir(parents=True, exist_ok=True)
    mf = out / "manifest.json"
    manifest = json.loads(mf.read_text()) if mf.exists() else {}
    texts = texts_in(script)
    for i, t in enumerate(texts, 1):
        name = hashlib.sha1(f"{VOICE}|{RATE}|{fix(t)}".encode()).hexdigest()[:16] + ".mp3"
        p = out / name
        if not p.exists() or p.stat().st_size == 0:
            await make(t, p)
            print(f"[{i}/{len(texts)}] {t[:60]}")
        manifest[t] = {"file": name, "ms": duration_ms(p)}
    mf.write_text(json.dumps(manifest, ensure_ascii=False, indent=1), encoding="utf-8")
    total = sum(manifest[t]["ms"] for t in texts) / 1000
    print(f"{len(texts)} ta jumla, jami ovoz {total / 60:.1f} daqiqa")


if __name__ == "__main__":
    asyncio.run(main(sys.argv[1], sys.argv[2]))
