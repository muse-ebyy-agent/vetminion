#!/usr/bin/env python3
"""Render the VetMinion demo video from real run transcripts.

Runs the demo commands (provider from VETMINION_DEMO_PROVIDER, default
echo), captures their actual output, renders terminal-style frames with
Pillow (type-on effect, title cards, captions), and encodes an MP4 with
ffmpeg. Re-run with VETMINION_DEMO_PROVIDER=zai (and ZAI_API_KEY set) to
produce the real-model cut from the same script.
"""

from __future__ import annotations

import os
import subprocess
import sys
import textwrap
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

ROOT = Path(__file__).resolve().parent.parent
FRAMES = ROOT / "demo" / "frames"
OUT = ROOT / "demo" / "vetminion-demo.mp4"
W, H = 1280, 720
BG = (13, 17, 23)
FG = (201, 209, 217)
GREEN = (63, 185, 80)
YELLOW = (210, 153, 34)
RED = (248, 81, 73)
DIM = (110, 118, 129)
FONT = ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSansMono.ttf", 20)
FONT_BIG = ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSansMono-Bold.ttf", 44)
FONT_MID = ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSansMono.ttf", 26)
FPS = 12
MAX_LINES = 26


def run(cmd: list[str], env_extra: dict | None = None) -> str:
    env = dict(os.environ)
    if env_extra:
        env.update(env_extra)
    proc = subprocess.run(
        cmd, cwd=ROOT, capture_output=True, text=True, timeout=600, env=env
    )
    return (proc.stdout or "") + (proc.stderr or "")


def wrap_lines(text: str, width: int = 92) -> list[str]:
    out: list[str] = []
    for raw in text.splitlines():
        if len(raw) <= width:
            out.append(raw)
        else:
            out.extend(textwrap.wrap(raw, width, subsequent_indent="  "))
    return out


class Renderer:
    def __init__(self) -> None:
        self.n = 0
        FRAMES.mkdir(parents=True, exist_ok=True)
        for old in FRAMES.glob("*.png"):
            old.unlink()

    def _save(self, img: Image.Image, seconds: float) -> None:
        for _ in range(max(1, int(seconds * FPS))):
            img.save(FRAMES / f"f{self.n:05d}.png")
            self.n += 1

    def card(self, title: str, lines: list[str], seconds: float = 3.0) -> None:
        img = Image.new("RGB", (W, H), BG)
        d = ImageDraw.Draw(img)
        d.text((80, 200), title, font=FONT_BIG, fill=GREEN)
        y = 290
        for line in lines:
            d.text((80, y), line, font=FONT_MID, fill=FG)
            y += 42
        self._save(img, seconds)

    def terminal(self, caption: str, command: str, output: str) -> None:
        lines = wrap_lines(output)
        # Type the command, then reveal output a few lines at a time.
        shown_cmd = ""
        for ch in command:
            shown_cmd += ch
            if len(shown_cmd) % 3 == 0:
                self._frame(caption, shown_cmd, [], cursor=True)
        self._frame(caption, command, [], cursor=False)
        self._save(self._img(caption, command, []), 0.4)
        visible: list[str] = []
        for line in lines:
            visible.append(line)
            view = visible[-MAX_LINES:]
            self._save(self._img(caption, command, view), 0.28)
        self._save(self._img(caption, command, visible[-MAX_LINES:]), 2.2)

    def _frame(self, caption, command, view, cursor=False):
        self._save(self._img(caption, command, view, cursor), 1 / FPS)

    def _img(self, caption, command, view, cursor=False):
        img = Image.new("RGB", (W, H), BG)
        d = ImageDraw.Draw(img)
        d.rectangle([0, 0, W, 46], fill=(22, 27, 34))
        d.text((16, 10), caption, font=FONT, fill=YELLOW)
        y = 64
        d.text((16, y), f"$ {command}" + ("▊" if cursor else ""), font=FONT, fill=GREEN)
        y += 30
        for line in view:
            color = FG
            if '"verdict": "gas"' in line or "8 passed" in line:
                color = GREEN
            elif '"verdict": "skip"' in line or "ENTRY_FEE" in line or "AI_BANNED" in line:
                color = RED
            elif '"verdict": "conditional"' in line or "TOKEN_PAYOUT" in line:
                color = YELLOW
            elif line.startswith("[approval]") or line.startswith("[vetminion]"):
                color = DIM
            d.text((16, y), line, font=FONT, fill=color)
            y += 24
        return img


def main() -> int:
    provider = os.environ.get("VETMINION_DEMO_PROVIDER", "echo")
    py = sys.executable
    home = "demo/video-home"
    subprocess.run(["rm", "-rf", home, "demo/video-out"], cwd=ROOT)

    r = Renderer()
    r.card(
        "VetMinion",
        [
            "Bounty & hackathon legitimacy vetting",
            "on the OpenMinion 0.1 Python SDK",
            "",
            f"Demo provider: {provider}",
        ],
        3.5,
    )

    out1 = run(
        [py, "-m", "vetminion", "vet",
         "https://superteam.fun/earn/listing/create-and-earn-with-transit-share-your-trading-experience",
         "--provider", provider, "--approval", "yes",
         "--home", home, "--out", "demo/video-out/transit",
         "--session-id", "video-transit"]
    )
    r.terminal(
        "1 · Vet a real Superteam listing (live fetch)",
        "vetminion vet <transit-url> --approval yes",
        out1,
    )

    out2 = run(
        [py, "-m", "vetminion", "vet", "examples/fee-trap-listing.txt",
         "--provider", provider, "--approval", "yes",
         "--home", home, "--out", "demo/video-out/fee-trap",
         "--session-id", "video-fee-trap"]
    )
    r.terminal(
        "2 · A fee-trap listing gets skipped, with evidence",
        "vetminion vet examples/fee-trap-listing.txt --approval yes",
        out2,
    )

    out3 = run([py, "-m", "vetminion", "history", "--home", home])
    r.terminal("3 · Durable vetting memory (ledger)", "vetminion history", out3)

    out4 = run([py, "-m", "pytest", "-q"])
    r.terminal("4 · Test suite", "pytest -q", out4)

    r.card(
        "VetMinion",
        [
            "Deterministic evidence. Rubric decides. Model explains.",
            "Approval-gated writes · structured verdicts · session memory",
            "",
            "Built for Cortensor Hackathon #5",
        ],
        4.0,
    )

    subprocess.run(
        [
            "ffmpeg", "-y", "-framerate", str(FPS),
            "-i", str(FRAMES / "f%05d.png"),
            "-c:v", "libx264", "-pix_fmt", "yuv420p", "-crf", "20",
            str(OUT),
        ],
        check=True,
        capture_output=True,
    )
    print(f"video: {OUT} ({r.n} frames, {r.n / FPS:.1f}s)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
