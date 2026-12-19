"""Оптимизация изображений слайдера: docs/originals/*.jpg -> frontend/static/img/*.webp

Каждое изображение приводится к ширине 1200 px (пропорции 16:9 сохраняются)
и сохраняется в WebP. Запуск из корня проекта:  python tools/optimize_images.py
Pillow ставится отдельно: pip install pillow (для самого сайта не нужен).
"""
import glob
import os

from PIL import Image

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SRC = os.path.join(ROOT, "docs", "originals")
DST = os.path.join(ROOT, "frontend", "static", "img")
WIDTH, QUALITY = 1200, 80


def main():
    os.makedirs(DST, exist_ok=True)
    rows = []
    for path in sorted(glob.glob(os.path.join(SRC, "*.jpg"))):
        name = os.path.splitext(os.path.basename(path))[0]
        img = Image.open(path).convert("RGB")
        height = round(img.height * WIDTH / img.width)
        img = img.resize((WIDTH, height), Image.LANCZOS)
        target = os.path.join(DST, name + ".webp")
        img.save(target, "WEBP", quality=QUALITY, method=6)
        before, after = os.path.getsize(path) / 1024, os.path.getsize(target) / 1024
        rows.append((name + ".jpg", before, after, 100 * (1 - after / before)))
    lines = ["| Файл | До (КБ) | После (КБ) | Экономия % |", "|---|---|---|---|"]
    lines += ["| %s | %.0f | %.0f | %.0f %% |" % r for r in rows]
    table = "\n".join(lines)
    with open(os.path.join(ROOT, "docs", "optimization.md"), "w", encoding="utf-8") as f:
        f.write("# Оптимизация изображений\n\nИсходники: `docs/originals/*.jpg` (1600×900). "
                "Результат: `frontend/static/img/*.webp` (1200×675, WebP, качество %d).\n\n%s\n" % (QUALITY, table))
    print(table)


if __name__ == "__main__":
    main()
