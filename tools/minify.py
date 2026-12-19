"""Лёгкая минификация: frontend/static/css/style.css -> style.min.css, js/app.js -> app.min.js.

CSS: убираются комментарии и лишние пробелы. JS: убираются комментарии, отступы и пустые строки
(имена переменных не меняются, переносы строк сохраняются). Для максимального сжатия на боевом сайте
используют cssnano и Terser. Запуск из корня проекта: python tools/minify.py
Файлы *.min.* создаются заново, править нужно только style.css и app.js.
"""
import os
import re

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
STATIC = os.path.join(ROOT, "frontend", "static")


def minify_css(text):
    text = re.sub(r"/\*.*?\*/", "", text, flags=re.S)
    text = re.sub(r"\s+", " ", text)
    text = re.sub(r"\s*([{};,>])\s*", r"\1", text)
    text = re.sub(r":\s+", ":", text)
    return text.replace(";}", "}").strip()


def minify_js(text):
    text = re.sub(r"/\*.*?\*/", "", text, flags=re.S)
    lines = []
    for line in text.splitlines():
        line = line.strip()
        if line and not line.startswith("//"):
            lines.append(line)
    return "\n".join(lines) + "\n"


def main():
    for rel, func in (("css/style.css", minify_css), ("js/app.js", minify_js)):
        src = os.path.join(STATIC, rel)
        dst = src.replace(".css", ".min.css").replace(".js", ".min.js")
        with open(src, encoding="utf-8") as f:
            original = f.read()
        result = func(original)
        with open(dst, "w", encoding="utf-8") as f:
            f.write(result)
        print("%s: %d -> %d байт (%.0f %%)" % (rel, len(original.encode()), len(result.encode()),
                                              100 * (1 - len(result.encode()) / len(original.encode()))))


if __name__ == "__main__":
    main()
