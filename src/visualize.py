"""Сохранение Mermaid-описания и рендеринг PNG."""

import shutil
import subprocess
from pathlib import Path


def write_mermaid_file(mermaid_text: str, png_path: Path) -> Path:
    """Сохраняет Mermaid-текст в .mmd файл рядом с будущим PNG."""
    mmd_path = png_path.with_suffix(".mmd")
    mmd_path.write_text(mermaid_text, encoding="utf-8")
    return mmd_path


def render_png(mmd_path: Path, png_path: Path) -> bool:
    """Рендерит PNG через mmdc, если он установлен."""
    mmdc = shutil.which("mmdc")
    if mmdc is None:
        return False
    subprocess.run(
        [mmdc, "-i", str(mmd_path), "-o", str(png_path)],
        check=True,
    )
    return True
