"""Сохранение PlantUML-описания, рендеринг и вывод изображения на экран."""

import os
import shutil
import subprocess
import sys
import urllib.request
import zlib
from pathlib import Path

PLANTUML_SERVER = "https://www.plantuml.com/plantuml/png/"
ALPHABET = "0123456789ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz-_"

MASK_2_BITS = 0x3
MASK_4_BITS = 0xF
MASK_6_BITS = 0x3F
SHIFT_2 = 2
SHIFT_4 = 4
SHIFT_6 = 6
FULL_CHUNK = 3
PAIR_CHUNK = 2


def write_plantuml_file(plantuml_text: str, png_path: Path) -> Path:
    """Сохраняет PlantUML-текст в .puml файл рядом с будущим PNG."""
    puml_path = png_path.with_suffix(".puml")
    puml_path.write_text(plantuml_text, encoding="utf-8")
    return puml_path


def encode3(b1: int, b2: int, b3: int) -> str:
    """Кодирует три байта по алфавиту PlantUML."""
    c1 = b1 >> SHIFT_2
    c2 = ((b1 & MASK_2_BITS) << SHIFT_4) | (b2 >> SHIFT_4)
    c3 = ((b2 & MASK_4_BITS) << SHIFT_2) | (b3 >> SHIFT_6)
    c4 = b3 & MASK_6_BITS
    return ALPHABET[c1] + ALPHABET[c2] + ALPHABET[c3] + ALPHABET[c4]


def plantuml_encode(text: str) -> str:
    """Кодирует диаграмму для PlantUML-сервера."""
    data = zlib.compress(text.encode("utf-8"))[2:-4]
    parts = []
    for i in range(0, len(data), FULL_CHUNK):
        chunk = data[i : i + FULL_CHUNK]
        if len(chunk) == FULL_CHUNK:
            parts.append(encode3(*chunk))
        elif len(chunk) == PAIR_CHUNK:
            parts.append(encode3(chunk[0], chunk[1], 0))
        else:
            parts.append(encode3(chunk[0], 0, 0))
    return "".join(parts)


def render_with_local_tool(puml_path: Path) -> bool:
    """Рендерит PNG локальной утилитой plantuml, если она есть."""
    tool = shutil.which("plantuml")
    if tool is None:
        return False
    subprocess.run([tool, "-tpng", str(puml_path)], check=True)
    return True


def render_with_server(plantuml_text: str, png_path: Path) -> bool:
    """Рендерит PNG через публичный PlantUML-сервер."""
    try:
        url = PLANTUML_SERVER + plantuml_encode(plantuml_text)
        request = urllib.request.Request(
            url,
            headers={"User-Agent": "depviz-student-project"},
        )
        with urllib.request.urlopen(request, timeout=30) as response:
            png_path.write_bytes(response.read())
        return True
    except Exception:
        return False


def render_png(puml_path: Path, plantuml_text: str, png_path: Path) -> bool:
    """Пробует локальный рендер, иначе - сервер."""
    if render_with_local_tool(puml_path):
        return True
    return render_with_server(plantuml_text, png_path)


def show_image(png_path: Path) -> None:
    """Выводит изображение графа на экран."""
    if sys.platform.startswith("win"):
        os.startfile(png_path)
    else:
        print(f"Изображение сохранено: {png_path}")
