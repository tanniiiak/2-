"""Точка входа CLI: анализ графа зависимостей пакетов Rust (Cargo)."""

import argparse
import sys
from pathlib import Path

from src.config import load_config
from src.errors import ConfigError
from src.stages import run_stage

EXIT_OK = 0
EXIT_CONFIG_ERROR = 1
EXIT_USAGE_ERROR = 2


def build_parser() -> argparse.ArgumentParser:
    """Собирает парсер аргументов командной строки."""
    parser = argparse.ArgumentParser(
        prog="depviz",
        description="Анализ графа зависимостей пакетов Rust (Cargo)",
    )
    parser.add_argument(
        "-c",
        "--config",
        required=True,
        type=Path,
        help="Путь к TOML-файлу конфигурации",
    )
    return parser


def main(argv: list[str] | None = None) -> int:
    """Запускает приложение и возвращает код выхода."""
    parser = build_parser()
    try:
        args = parser.parse_args(argv)
    except SystemExit as exc:
        return EXIT_USAGE_ERROR if exc.code else EXIT_OK

    try:
        config = load_config(args.config)
    except ConfigError as exc:
        print(f"Ошибка конфигурации: {exc}", file=sys.stderr)
        return EXIT_CONFIG_ERROR

    try:
        return run_stage(config)
    except ConfigError as exc:
        print(f"Ошибка: {exc}", file=sys.stderr)
        return EXIT_CONFIG_ERROR


if __name__ == "__main__":
    raise SystemExit(main())
