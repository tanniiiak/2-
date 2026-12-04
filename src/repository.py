"""Получение прямых зависимостей пакетов Java (Maven) по URL репозитория."""

import re
import urllib.request
import xml.etree.ElementTree as ET
from dataclasses import dataclass

from src.errors import ConfigError

CENTRAL_URL = "https://repo1.maven.org/maven2"
PROPERTY_PATTERN = re.compile(r"^\$\{[^}]+\}$")
MIN_URL_PARTS = 4
BRANCH_PART = 3


class RepositoryError(ConfigError):
    """Ошибка получения данных о зависимостях."""


@dataclass(frozen=True)
class Dependency:
    """Координаты зависимости в формате Maven."""

    group: str
    artifact: str
    version: str | None

    @property
    def name(self) -> str:
        return f"{self.group}:{self.artifact}"

    @property
    def full_name(self) -> str:
        version = self.version if self.version else "?"
        return f"{self.group}:{self.artifact}:{version}"


def download(url: str) -> str:
    """Скачивает текст по URL через стандартную библиотеку."""
    request = urllib.request.Request(
        url,
        headers={"User-Agent": "depviz-student-project"},
    )
    try:
        with urllib.request.urlopen(request, timeout=20) as response:
            return response.read().decode("utf-8")
    except Exception as exc:
        raise RepositoryError(f"Не удалось скачать {url}: {exc}") from exc


def download_bytes(url: str) -> bytes:
    """Скачивает бинарные данные по URL."""
    request = urllib.request.Request(
        url,
        headers={"User-Agent": "depviz-student-project"},
    )
    try:
        with urllib.request.urlopen(request, timeout=30) as response:
            return response.read()
    except Exception as exc:
        raise RepositoryError(f"Не удалось скачать {url}: {exc}") from exc


def raw_file_url(
    repo_url: str,
    filename: str,
    subpath: str = "",
) -> str:
    """Преобразует URL репозитория в URL сырого файла."""
    url = repo_url.rstrip("/")
    if url.endswith(".git"):
        url = url[:-4]
    if "github.com/" in url:
        rest = url.split("github.com/", 1)[1]
        parts = rest.split("/")
        branch = "HEAD"
        if len(parts) >= MIN_URL_PARTS and parts[2] == "tree":
            branch = parts[BRANCH_PART]
        base = (
            f"https://raw.githubusercontent.com/"
            f"{parts[0]}/{parts[1]}/{branch}"
        )
    elif "gitlab.com/" in url:
        rest = url.split("gitlab.com/", 1)[1]
        parts = rest.split("/")
        has_branch = len(parts) >= MIN_URL_PARTS and parts[2] == "-"
        branch = parts[BRANCH_PART] if has_branch else "HEAD"
        base = f"https://gitlab.com/{parts[0]}/{parts[1]}/-/raw/{branch}"
    elif "bitbucket.org/" in url:
        rest = url.split("bitbucket.org/", 1)[1]
        parts = rest.split("/")
        base = f"https://bitbucket.org/{parts[0]}/{parts[1]}/raw/HEAD"
    else:
        base = f"{url}/raw/HEAD"
    if subpath:
        return f"{base}/{subpath}/{filename}"
    return f"{base}/{filename}"


def parse_xml(text: str) -> ET.Element:
    """Парсит XML-текст и возвращает корневой элемент."""
    try:
        return ET.fromstring(text)
    except ET.ParseError as exc:
        raise RepositoryError(f"Некорректный XML: {exc}") from exc


def local_name(tag: str) -> str:
    """Отрезает namespace у имени тега."""
    return tag.split("}")[-1]


def find_child(element: ET.Element, name: str) -> ET.Element | None:
    """Ищет первого прямого потомка с заданным локальным именем."""
    for child in element:
        if local_name(child.tag) == name:
            return child
    return None


def find_children(element: ET.Element, name: str) -> list[ET.Element]:
    """Ищет всех прямых потомков с заданным локальным именем."""
    return [c for c in element if local_name(c.tag) == name]


def tag_text(element: ET.Element | None, name: str) -> str | None:
    """Возвращает текст дочернего тега или None."""
    if element is None:
        return None
    child = find_child(element, name)
    if child is not None and child.text:
        return child.text.strip()
    return None


def pom_coordinates(root: ET.Element) -> tuple[str | None, str | None]:
    """Возвращает groupId и artifactId проекта."""
    group = tag_text(root, "groupId")
    if group is None:
        group = tag_text(find_child(root, "parent"), "groupId")
    return group, tag_text(root, "artifactId")


def parse_dependency(element: ET.Element) -> Dependency | None:
    """Разбирает один тег dependency."""
    group = tag_text(element, "groupId")
    artifact = tag_text(element, "artifactId")
    if not group or not artifact:
        return None
    return Dependency(group, artifact, tag_text(element, "version"))


def pom_dependencies(root: ET.Element) -> list[Dependency]:
    """Возвращает прямые зависимости проекта без test-зависимостей."""
    result = []
    for section in find_children(root, "dependencies"):
        for element in find_children(section, "dependency"):
            if tag_text(element, "scope") == "test":
                continue
            if tag_text(element, "optional") == "true":
                continue
            dep = parse_dependency(element)
            if dep is not None:
                result.append(dep)
    return result


def pom_modules(root: ET.Element) -> list[str]:
    """Возвращает список модулей многомодульного проекта."""
    result = []
    for modules_tag in find_children(root, "modules"):
        for module in list(modules_tag):
            if module.text and module.text.strip():
                result.append(module.text.strip())
    return result


def pom_properties(root: ET.Element) -> dict[str, str]:
    """Возвращает свойства проекта из секции properties."""
    props = {}
    for section in find_children(root, "properties"):
        for child in section:
            if child.text and child.text.strip():
                props[local_name(child.tag)] = child.text.strip()
    return props


def pom_dependency_management(
    root: ET.Element,
) -> dict[tuple[str, str], str]:
    """Версии зависимостей из секции dependencyManagement."""
    managed = {}
    for dm in find_children(root, "dependencyManagement"):
        for section in find_children(dm, "dependencies"):
            for element in find_children(section, "dependency"):
                if tag_text(element, "scope") == "import":
                    continue
                dep = parse_dependency(element)
                version = tag_text(element, "version")
                if dep is not None and version:
                    managed[(dep.group, dep.artifact)] = version
    return managed


def parse_pom(text: str) -> dict:
    """Парсит pom.xml и возвращает данные проекта."""
    root = parse_xml(text)
    group, artifact = pom_coordinates(root)
    return {
        "group": group,
        "artifact": artifact,
        "dependencies": pom_dependencies(root),
        "modules": pom_modules(root),
        "properties": pom_properties(root),
        "managed": pom_dependency_management(root),
    }


def resolve_version(
    version: str | None,
    properties: dict[str, str],
) -> str | None:
    """Подставляет свойство вида ${name} из секции properties."""
    if version is None or not PROPERTY_PATTERN.match(version):
        return version
    return properties.get(version[2:-1])


def apply_versions(
    deps: list[Dependency],
    properties: dict[str, str],
    managed: dict[tuple[str, str], str],
) -> list[Dependency]:
    """Восстанавливает версии через dependencyManagement и свойства."""
    result = []
    for dep in deps:
        version = dep.version
        if version is None:
            version = managed.get((dep.group, dep.artifact))
        version = resolve_version(version, properties)
        result.append(Dependency(dep.group, dep.artifact, version))
    return result


def matches(
    package_name: str,
    group: str | None,
    artifact: str | None,
) -> bool:
    """Проверяет, что pom соответствует имени пакета из конфигурации."""
    if artifact is None:
        return False
    if ":" in package_name:
        wanted = ":".join(package_name.split(":")[:2])
        return f"{group}:{artifact}" == wanted
    return package_name == artifact


def fetch_pom_data(repo_url: str, subpath: str = "") -> dict:
    """Скачивает и парсит pom.xml по субпути в репозитории."""
    text = download(raw_file_url(repo_url, "pom.xml", subpath))
    return parse_pom(text)


def get_direct_dependencies(
    repo_url: str,
    package_name: str,
) -> list[str]:
    """Ищет пакет в корне репозитория или среди модулей."""
    root = fetch_pom_data(repo_url)
    if matches(package_name, root["group"], root["artifact"]):
        deps = apply_versions(
            root["dependencies"],
            root["properties"],
            root["managed"],
        )
        return [d.full_name for d in deps]
    for module in root["modules"]:
        data = fetch_pom_data(repo_url, module)
        if matches(package_name, data["group"], data["artifact"]):
            props = {**root["properties"], **data["properties"]}
            deps = apply_versions(data["dependencies"], props, root["managed"])
            return [d.full_name for d in deps]
    raise RepositoryError(
        f"Пакет '{package_name}' не найден в репозитории {repo_url}"
    )


def metadata_url(group: str, artifact: str) -> str:
    """URL maven-metadata.xml в Central."""
    path = f"{group.replace('.', '/')}/{artifact}"
    return f"{CENTRAL_URL}/{path}/maven-metadata.xml"


def central_pom_url(group: str, artifact: str, version: str) -> str:
    """URL pom.xml конкретной версии в Central."""
    base = f"{CENTRAL_URL}/{group.replace('.', '/')}/{artifact}/{version}"
    return f"{base}/{artifact}-{version}.pom"


def latest_release(group: str, artifact: str) -> str:
    """Возвращает последнюю release-версию пакета из Central."""
    root = parse_xml(download(metadata_url(group, artifact)))
    release = tag_text(find_child(root, "versioning"), "release")
    if not release:
        raise RepositoryError(f"Не найдена версия для {group}:{artifact}")
    return release


def central_dependencies(group: str, artifact: str) -> list[str]:
    """Возвращает прямые зависимости пакета из Maven Central."""
    version = latest_release(group, artifact)
    data = parse_pom(download(central_pom_url(group, artifact, version)))
    return [d.name for d in data["dependencies"]]


def make_maven_get_deps() -> callable:
    """Возвращает get_deps с кэшем для построения транзитивного графа."""
    cache: dict[str, list[str]] = {}

    def get_deps(name: str) -> list[str]:
        if name in cache:
            return cache[name]
        group, artifact = name.split(":", 1)
        deps = central_dependencies(group, artifact)
        cache[name] = deps
        return deps

    return get_deps
