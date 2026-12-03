"""Получение прямых зависимостей пакетов Rust (Cargo) по URL репозитория."""

import json
import tomllib
import urllib.request

from src.errors import ConfigError


class RepositoryError(ConfigError):
    """Ошибка получения данных о зависимостях."""


def download_text(url: str) -> str:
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


def raw_cargo_url(repo_url: str, subpath: str = "") -> str:
    """Преобразует URL репозитория в URL сырого Cargo.toml."""
    url = repo_url.rstrip("/")
    if url.endswith(".git"):
        url = url[:-4]
    if "github.com/" in url:
        rest = url.split("github.com/", 1)[1]
        parts = rest.split("/")
        branch = "HEAD"
        if len(parts) >= 4 and parts[2] == "tree":
            branch = parts[3]
        base = (
            f"https://raw.githubusercontent.com/"
            f"{parts[0]}/{parts[1]}/{branch}"
        )
    elif "gitlab.com/" in url:
        rest = url.split("gitlab.com/", 1)[1]
        parts = rest.split("/")
        branch = parts[3] if len(parts) >= 4 and parts[2] == "-" else "HEAD"
        base = f"https://gitlab.com/{parts[0]}/{parts[1]}/-/raw/{branch}"
    elif "bitbucket.org/" in url:
        rest = url.split("bitbucket.org/", 1)[1]
        parts = rest.split("/")
        base = (
            f"https://bitbucket.org/{parts[0]}/{parts[1]}/raw/HEAD"
        )
    else:
        base = f"{url}/raw/HEAD"
    if subpath:
        return f"{base}/{subpath}/Cargo.toml"
    return f"{base}/Cargo.toml"


def parse_manifest(text: str) -> dict:
    """Парсит Cargo.toml и возвращает словарь."""
    try:
        return tomllib.loads(text)
    except tomllib.TOMLDecodeError as exc:
        raise RepositoryError(f"Некорректный Cargo.toml: {exc}") from exc


def manifest_name(data: dict) -> str | None:
    """Возвращает имя пакета из манифеста."""
    package = data.get("package")
    if isinstance(package, dict):
        return package.get("name")
    return None


def manifest_dependencies(data: dict) -> list[str]:
    """Возвращает имена прямых зависимостей из секции [dependencies]."""
    deps = data.get("dependencies")
    if not isinstance(deps, dict):
        return []
    return sorted(deps.keys())


def workspace_members(data: dict) -> list[str]:
    """Возвращает членов воркспейса без glob-шаблонов."""
    workspace = data.get("workspace")
    if not isinstance(workspace, dict):
        return []
    members = workspace.get("members", [])
    return [m for m in members if isinstance(m, str) and "*" not in m]


def fetch_manifest(repo_url: str, subpath: str = "") -> dict:
    """Скачивает и парсит Cargo.toml по субпути в репозитории."""
    return parse_manifest(download_text(raw_cargo_url(repo_url, subpath)))


def get_direct_dependencies(repo_url: str, package_name: str) -> list[str]:
    """Ищет пакет в корне репозитория или в членах воркспейса."""
    root = fetch_manifest(repo_url)
    if manifest_name(root) == package_name:
        return manifest_dependencies(root)
    for member in workspace_members(root):
        data = fetch_manifest(repo_url, member)
        if manifest_name(data) == package_name:
            return manifest_dependencies(data)
    raise RepositoryError(
        f"Пакет '{package_name}' не найден в репозитории {repo_url}"
    )


def cratesio_dependencies(package_name: str) -> list[str]:
    """Возвращает прямые зависимости пакета через API crates.io."""
    url = (
        "https://crates.io/api/v1/crates/"
        f"{package_name}/dependencies"
    )
    text = download_text(url)
    try:
        data = json.loads(text)
    except json.JSONDecodeError as exc:
        raise RepositoryError(f"Плохой ответ crates.io: {exc}") from exc
    deps = []
    for item in data.get("dependencies", []):
        if item.get("kind") == "normal" and item.get("crate_id"):
            deps.append(item["crate_id"])
    return sorted(set(deps))
