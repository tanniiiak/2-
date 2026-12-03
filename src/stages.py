"""Логика отдельных этапов: 2 - сбор данных, 3 - граф, 4 - порядок, 5 - визуализация."""

from pathlib import Path

from src.config import AppConfig
from src.errors import ConfigError
from src.graph import (
    build_transitive_graph,
    load_order,
    reverse_edges,
    to_mermaid,
)
from src.repository import (
    RepositoryError,
    cratesio_dependencies,
    get_direct_dependencies,
)
from src.test_repo import load_test_repo


def make_get_deps(config: AppConfig) -> callable:
    """Возвращает функцию получения прямых зависимостей для режима."""
    if config.work_mode == "test":
        graph = load_test_repo(config.repository_source)
        return lambda pkg: graph.get(pkg, [])
    return cratesio_dependencies


def collect_subgraph(config: AppConfig) -> tuple[dict[str, list[str]], bool]:
    """Строит транзитивный граф для пакета из конфигурации."""
    get_deps = make_get_deps(config)
    return build_transitive_graph(
        config.package_name,
        get_deps,
        config.max_depth,
    )


def is_visible(node: str, start: str, config: AppConfig) -> bool:
    """Проверяет фильтр подстроки для вывода."""
    if node == start:
        return True
    if not config.filter_substring:
        return True
    return config.filter_substring not in node


def print_edges(subgraph: dict[str, list[str]], config: AppConfig) -> None:
    """Печатает список смежности графа."""
    start = config.package_name
    for node in sorted(subgraph):
        if not is_visible(node, start, config):
            continue
        children = [
            child
            for child in sorted(subgraph[node])
            if is_visible(child, start, config)
        ]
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
    """Этап 3: транзитивный граф через DFS без рекурсии."""
    subgraph, has_cycle = collect_subgraph(config)
    if config.reverse_mode:
        subgraph = reverse_edges(subgraph)
        title = f"Обратные зависимости пакета '{config.package_name}':"
    else:
        title = f"Граф зависимостей пакета '{config.package_name}':"
    print(title)
    if has_cycle:
        print("  Обнаружены циклические зависимости (обработаны корректно)")
    print_edges(subgraph, config)
    return 0


def print_load_order(order: list[str], total: int) -> None:
    """Печатает порядок загрузки и предупреждение про циклы."""
    for number, node in enumerate(order, start=1):
        print(f"  {number}. {node}")
    if len(order) < total:
        print("  Внимание: из-за циклов полный порядок загрузки невозможен")


def run_stage4(config: AppConfig) -> int:
    """Этап 4: порядок загрузки зависимостей."""
    subgraph, _ = collect_subgraph(config)
    order = load_order(subgraph)
    print(f"Порядок загрузки зависимостей пакета '{config.package_name}':")
    print_load_order(order, len(subgraph))
    print()
    print("Сравнение с cargo: наш список - один из допустимых")
    print("топологических порядков. Cargo может выбирать другой,")
    print("так как собирает пакеты параллельно и учитывает lockfile,")
    print("фичи и dev-зависимости, поэтому расхождения - норма.")
    return 0


def run_stage5(config: AppConfig) -> int:
    """Этап 5: Mermaid-описание и PNG-изображение графа."""
    from src.visualize import render_png, write_mermaid_file

    subgraph, _ = collect_subgraph(config)
    text = to_mermaid(subgraph)
    png_path = Path(f"{config.package_name}.png")
    mmd_path = write_mermaid_file(text, png_path)
    print(f"Mermaid-описание сохранено: {mmd_path}")
    if render_png(mmd_path, png_path):
        print(f"Изображение сохранено: {png_path}")
    else:
        print("mmdc не найден в системе. Установите его командой:")
        print("  npm install -g @mermaid-js/mermaid-cli")
        print("Или вставьте текст из .mmd файла на https://mermaid.live")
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


__all__ = ["RepositoryError", "run_stage"]
