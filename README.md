# Вариант 13. Практическая работа

Инструмент визуализации графа зависимостей для менеджера пакетов
Java (Maven). Готовые средства (менеджеры пакетов, библиотеки) для
получения зависимостей не используются: данные получаются напрямую
через HTTP (стандартная библиотека `urllib`) и парсятся вручную
(`xml.etree`, `tomllib`).

## 1. Общее описание

CLI-приложение `depviz` строит граф зависимостей Maven-пакета и
выполняет над ним операции по этапам:

- **Этап 2** - сбор данных: прямые зависимости пакета из `pom.xml`,
  найденного по URL репозитория (GitHub, GitLab, Bitbucket);
- **Этап 3** - построение транзитивного графа алгоритмом BFS с
  рекурсией, фильтрация пакетов по подстроке, обработка циклов.
  Поддерживается тестовый режим: вместо URL репозитория задаётся
  файл, где пакеты называются большими латинскими буквами;
- **Этап 4** - вывод обратных зависимостей (пакеты, которые зависят
  от заданного) тем же алгоритмом обхода;
- **Этап 5** - визуализация: текстовое представление графа на языке
  PlantUML, сохранение изображения и вывод его на экран.

## 2. Описание функций и настроек

### Настройки (конфигурационный файл TOML)

| Параметр | Тип | Описание |
|---|---|---|
| `package_name` | строка | Имя анализируемого пакета, например `com.google.guava:guava` |
| `repository_source` | строка | URL репозитория (online) или путь к файлу тестового репозитория (test) |
| `work_mode` | строка | `online` или `test` |
| `filter_substring` | строка | Подстрока; пакеты, содержащие её, исключаются из анализа (пустая строка - не фильтровать) |
| `stage` | целое | Номер этапа: 2, 3, 4 или 5 |

### Модули и функции

**`src/main.py`** - точка входа.

- `build_parser()` - парсер аргументов командной строки;
- `main()` - загрузка конфигурации и запуск этапа.

**`src/config.py`** - загрузка и валидация TOML-конфигурации.

- `load_toml(path)` - чтение TOML-файла;
- `check_required_fields(data)` - проверка обязательных полей;
- `check_string_field(data, name, allow_empty)` - проверка строковых полей;
- `check_work_mode(data)` - допустимость `work_mode`;
- `check_online_source(data)` / `check_test_source(data)` - проверка источника;
- `validate(data)` - полная валидация и сборка `AppConfig`;
- `load_config(path)` - загрузка и валидация за один вызов.

**`src/repository.py`** - получение данных о зависимостях Maven.

- `download(url)` / `download_bytes(url)` - скачивание по URL;
- `raw_file_url(repo_url, filename, subpath)` - URL сырого файла в репозитории;
- `parse_xml(text)` - безопасный парсинг XML;
- `find_child` / `find_children` / `tag_text` - работа с XML без namespace;
- `parse_pom(text)` - разбор `pom.xml` (координаты, зависимости, модули);
- `pom_dependencies(root)` - прямые зависимости без `test`-scope;
- `get_direct_dependencies(repo_url, package_name)` - этап 2: поиск пакета
  в корне или среди модулей репозитория;
- `latest_release(group, artifact)` - последняя release-версия в Maven Central;
- `central_dependencies(group, artifact)` - зависимости пакета из Central;
- `make_maven_get_deps()` - функция `get_deps` с кэшем для этапов 3-5.

**`src/graph.py`** - операции над графом.

- `bfs_recursive(start, get_deps)` - обход в ширину с рекурсией
  (возвращает граф и флаг цикла);
- `is_ancestor(ancestor, node, parents)` - проверка предка для
  обнаружения циклов;
- `exclude_substring(get_deps, substring)` - фильтрация пакетов;
- `reverse_edges(graph)` - разворот рёбер для обратных зависимостей;
- `to_plantuml(subgraph)` - текст диаграммы PlantUML.

**`src/stages.py`** - обработчики этапов.

- `make_get_deps(config)` - источник зависимостей по режиму работы;
- `collect_subgraph(config)` - построение графа для этапов 3-5;
- `run_stage2` / `run_stage3` / `run_stage4` / `run_stage5` - логика этапов;
- `run_stage(config)` - диспетчер этапов.

**`src/visualize.py`** - визуализация.

- `write_plantuml_file(text, png_path)` - сохранение `.puml`;
- `plantuml_encode(text)` - кодирование диаграммы для сервера PlantUML;
- `render_png(puml_path, text, png_path)` - рендеринг (локальный
  `plantuml` либо сервер);
- `show_image(png_path)` - вывод изображения на экран.

**`src/test_repo.py`** - тестовый репозиторий.

- `load_test_repo(path)` - загрузка графа из файла;
- `check_package_name(name, line_number)` - имена только из больших
  латинских букв (допускаются цифры, `_`, `-`).

## 3. Сборка и запуск тестов

Требуется Python 3.11+ (нужен стандартный модуль `tomllib`).
Сторонние библиотеки для работы приложения не нужны.

Запуск приложения:

```bash
python -m src.main -c config.example.toml
# или через Makefile
make run
```

Запуск тестов (нужен `pytest`):

```bash
python -m pytest -q
# или
make test
```

## 4. Примеры использования

Этап 2 (online, прямые зависимости из репозитория):

```bash
python -m src.main -c config.example.toml
```

Этапы 3-5 (тестовый репозиторий). Конфиг `config.test.toml`:

```toml
package_name = "A"
repository_source = "test_repo.txt"
work_mode = "test"
stage = 3
filter_substring = ""
```

```bash
python -m src.main -c config.test.toml   # этап 3: граф
# поменять stage на 4 - обратные зависимости
# поменять stage на 5 - PlantUML + изображение на экране
```

Разные случаи на тестовом репозитории `test_repo.txt`:

- пакет `A` - граф с циклическими зависимостями (B -> C -> D -> E -> B);
- пакет `F` - граф без циклов (F -> G);
- пакет `D` на этапе 4 - обратные зависимости D: B, C, A, E;
- `filter_substring = "C"` на этапе 3 - пакеты с подстрокой `C`
  исключаются из анализа.

Для рендеринга PNG локально нужна утилита `plantuml`; без неё
изображение запрашивается с сервера plantuml.com (нужен интернет).
