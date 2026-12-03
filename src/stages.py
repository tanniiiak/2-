"""Логика этапов: сбор данных, граф, обратные зависимости, визуализация."""

from pathlib import Path

from src.config import AppConfig
from src.errors import ConfigError
from src.graph import (
    bfs_recursive,
    exclude_substring,
    reverse_edges,
    to_plantuml,
)
from src.repository import get_direct_dependencies, make_maven_get_deps
from src.test_repo import load_test_repo


def make_get_deps(config: AppConfig) -> callable:
    """Возвращает функцию получения прямых зависимостей для режима."""
    if config.work_mode == "test":
        graph = load_test_repo(config.repository_source)
        get_deps = lambda pkg: graph.get(pkg, [])
    else:
        get_deps = make_maven_get_deps()
    return exclude_substring(get_deps, config.filter_substring)


def collect_subgraph(config: AppConfig) -> tuple[dict[str, list[str]], bool]:
    """Строит граф зависимостей пакета из конфигурации."""
    get_deps = make_get_deps(config)
    return bfs_recursive(config.package_name, get_deps)


def print_edges(subgraph: dict[str, list[str]]) -> None:
    """Печатает список смежности графа."""
    for node in sorted(subgraph):
        children = sorted(subgraph[node])
        tail = ", ".join(children) if children else "-"
        print(f"  {node}: {tail}")


def run_stage2(config: AppConfig) -> int:
    """Этап 2: вывод прямых зависимостей по URL репозитория."""
    deps = get_direct_dependencies(
        config.repository_source,
        config.package_name,
    )
    print(f"Прямые зависимости пакета '{config.package_name}':")
    if not deps:
        print("  (зависимостей нет)")
    for dep in deps:
        print(f"  {dep}")
    return 0


def run_stage3(config: AppConfig) -> int:
    """Этап 3: граф зависимостей через рекурсивный BFS."""
    subgraph, has_cycle = collect_subgraph(config)
    print(
        f"Граф зависимостей пакета '{config.package_name}' "
        "(рекурсивный BFS):"
    )
    if config.filter_substring:
        print(
            "  Исключены пакеты с подстрокой "
            f"'{config.filter_substring}'"
        )
    if has_cycle:
        print("  Обнаружены циклические зависимости (обработаны корректно)")
    print_edges(subgraph)
    return 0


def run_stage4(config: AppConfig) -> int:
    """Этап 4: обратные зависимости тем же алгоритмом обхода."""
    subgraph, _ = collect_subgraph(config)
    reversed_graph = reverse_edges(subgraph)
    get_deps = lambda pkg: reversed_graph.get(pkg, [])
    reverse_subgraph, has_cycle = bfs_recursive(config.package_name, get_deps)
    print(f"Обратные зависимости пакета '{config.package_name}':")
    if has_cycle:
        print("  Обнаружены циклические зависимости (обработаны корректно)")
    print_edges(reverse_subgraph)
    if len(reverse_subgraph) <= 1:
        print(
            "  В online-режиме видна только достижимая вперёд "
            "часть графа, поэтому обратных зависимостей нет"
        )
    return 0


def run_stage5(config: AppConfig) -> int:
    """Этап 5: PlantUML-описание и изображение на экране."""
    from src.visualize import render_png, show_image, write_plantuml_file

    subgraph, _ = collect_subgraph(config)
    text = to_plantuml(subgraph)
    safe_name = config.package_name.replace(":", "_")
    png_path = Path(f"{safe_name}.png")
    puml_path = write_plantuml_file(text, png_path)
    print(f"PlantUML-описание сохранено: {puml_path}")
    if render_png(puml_path, text, png_path):
        print(f"Изображение сохранено: {png_path}")
        show_image(png_path)
    else:
        print("Не удалось отрендерить PNG")
        print("Нужна утилита plantuml или доступ в интернет")
        print("Вставьте текст из .puml файла")
        print("на https://www.plantuml.com/plantuml")
    print()
    print("Сравнение со штатными инструментами: mvn dependency:tree")
    print("выводит дерево с учётом scope и dependencyManagement, поэтому")
    print("набор узлов может отличаться от нашего графа - это ожидаемо.")
    return 0


STAGE_HANDLERS = {
    2: run_stage2,
    3: run_stage3,
    4: run_stage4,
    5: run_stage5,
}


def run_stage(config: AppConfig) -> int:
    """Запускает обработчик этапа из конфигурации."""
    handler = STAGE_HANDLERS.get(config.stage)
    if handler is None:
        raise ConfigError(f"Неизвестный этап: {config.stage}")
    return handler(config)
