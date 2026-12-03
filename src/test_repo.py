"""Чтение и проверка графа из тестового файла."""

import re

from src.errors import ConfigError

NAME_PATTERN = re.compile(r"^[A-Z][A-Z0-9_-]*$")


class TestRepositoryError(ConfigError):
    """Ошибка чтения тестового репозитория."""


def check_package_name(name: str, line_number: int) -> None:
    """Проверяет, что имя пакета - большие латинские буквы."""
    if not NAME_PATTERN.match(name):
        raise TestRepositoryError(
            f"Строка {line_number}: имя пакета '{name}' должно состоять "
            "из больших латинских букв (допускаются цифры, '_' и '-')"
        )


def parse_line(parts: list[str], line_number: int) -> tuple[str, list[str]]:
    """Разбирает одну строку файла на пакет и его зависимости."""
    package = parts[0]
    deps = parts[1:] if len(parts) > 1 else []
    check_package_name(package, line_number)
    for dep in deps:
        check_package_name(dep, line_number)
    return package, deps


def load_test_repo(path: str) -> dict[str, list[str]]:
    """Загружает граф зависимостей из текстового файла."""
    graph: dict[str, list[str]] = {}
    try:
        with open(path, "r", encoding="utf-8") as handle:
            for line_number, line in enumerate(handle, start=1):
                parts = line.strip().split()
                if not parts:
                    continue
                package, deps = parse_line(parts, line_number)
                graph[package] = deps
    except TestRepositoryError:
        raise
    except Exception as exc:
        raise TestRepositoryError(f"Ошибка чтения файла: {exc}") from exc
    return graph
