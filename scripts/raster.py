"""bento.mjs 가 그린 타일(svg)을 크롬으로 한 번에 찍어 webp 로 자른다. bento.mjs 가 부른다.

사파리 엔진(아이폰·아이패드는 모든 브라우저)은 foreignObject 가 든 svg 를 줄여 보일 때 안쪽 HTML 을 같이 줄이지 않아
오른쪽과 아래가 잘린다. 그래서 README 에는 svg 를 직접 걸지 않고 구운 그림을 건다.

python scripts/raster.py <jobs.json>   # [{"svg": 경로, "out": 경로, "w": px, "h": px}, ...]
필요: 크롬(CHROME 환경 변수로 경로 지정 가능), pip install pillow
"""
import json
import subprocess
import sys
import tempfile
from pathlib import Path

from PIL import Image

from render import find_chrome

SCALE = 2
QUALITY = 90


def main():
    jobs = json.loads(Path(sys.argv[1]).read_text(encoding="utf-8"))
    tops, y = [], 0
    for job in jobs:
        tops.append(y)
        y += job["h"]
    width = max(job["w"] for job in jobs)
    imgs = "".join(
        f'<img src="{Path(job["svg"]).as_uri()}" style="position:absolute;left:0;top:{top}px;width:{job["w"]}px;height:{job["h"]}px">'
        for job, top in zip(jobs, tops)
    )
    with tempfile.TemporaryDirectory() as tmp:
        page, png = Path(tmp) / "sheet.html", Path(tmp) / "sheet.png"
        page.write_text(f'<!doctype html><meta charset="utf-8"><body style="margin:0">{imgs}</body>', encoding="utf-8")
        subprocess.run([
            find_chrome(), "--headless=new", "--disable-gpu", "--no-sandbox", "--hide-scrollbars",
            "--allow-file-access-from-files", f"--user-data-dir={tmp}/prof", "--default-background-color=00000000",
            f"--force-device-scale-factor={SCALE}", f"--window-size={width},{y}", "--virtual-time-budget=4000",
            f"--screenshot={png}", page.as_uri(),
        ], check=True, capture_output=True, timeout=120)
        sheet = Image.open(png).convert("RGBA")
        if sheet.size != (width * SCALE, y * SCALE):
            raise SystemExit(f"찍힌 크기가 다르다: {sheet.size}, 기대 {(width * SCALE, y * SCALE)}")
        for job, top in zip(jobs, tops):
            tile = sheet.crop((0, top * SCALE, job["w"] * SCALE, (top + job["h"]) * SCALE))
            if tile.getextrema()[3][1] == 0:
                raise SystemExit(f"빈 그림이 찍혔다: {job['out']}")
            tile.save(job["out"], "WEBP", quality=QUALITY, method=6)


if __name__ == "__main__":
    main()
