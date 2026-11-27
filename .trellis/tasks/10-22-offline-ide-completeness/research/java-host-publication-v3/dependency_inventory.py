"""Local full-suite source/test-data inventory; never invokes package tools.

Resolve package URIs with the same local-file rule used by the published OHOS
binding helper. Asset/font trees are a deliberate superset of the current app
and core pubspec declarations. This is not an SDK/native binary attestation.
"""
from __future__ import annotations

import hashlib
import json
import pathlib
import urllib.parse
import urllib.request


def file_digest(path):
    digest = hashlib.sha256()
    with path.open("rb") as source:
        for block in iter(lambda: source.read(1024 * 1024), b""):
            digest.update(block)
    return digest.hexdigest()


def metadata_digest(value):
    return hashlib.sha256(json.dumps(value, sort_keys=True, separators=(",", ":")).encode()).hexdigest()


def resolve_local(config, uri, *, strict=True):
    if not isinstance(uri, str) or not uri:
        raise ValueError("Resolved package URI must be a nonempty string")
    resolved = urllib.parse.urlsplit(urllib.parse.urljoin(config.as_uri(), uri))
    if resolved.scheme != "file" or resolved.netloc not in ("", "localhost"):
        raise ValueError("Full-suite dependencies must resolve to local file URIs")
    return pathlib.Path(urllib.request.url2pathname(resolved.path)).resolve(strict=strict)


def full_dependency_inputs(repo, config_path, *, external_fonts=()):
    repo = pathlib.Path(repo).resolve(strict=True)
    config_path = pathlib.Path(config_path).resolve(strict=True)
    config = json.loads(config_path.read_text(encoding="utf-8-sig"))
    packages = config.get("packages")
    if not isinstance(packages, list) or not packages:
        raise ValueError("Full-suite inventory requires resolved packages")
    names = [item.get("name") if isinstance(item, dict) else None for item in packages]
    if (any(not isinstance(name, str) or not name for name in names)
            or len(names) != len(set(names)) or names.count("qfli_studio_core") != 1):
        raise ValueError("Resolved package names must be unique and contain one core")
    result = {}

    def add(path, key):
        if key in result:
            raise ValueError("Repeated full-suite input: " + key)
        result[key] = file_digest(path)

    def tree(root, prefix):
        if not root.is_dir():
            return
        physical = root.resolve(strict=True)
        for path in sorted(root.rglob("*")):
            if path.is_file():
                if not path.resolve(strict=True).is_relative_to(physical):
                    raise ValueError("Full-suite input escapes inventoried tree: " + str(path))
                add(path, prefix + path.relative_to(root).as_posix())

    for package in sorted(packages, key=lambda item: item["name"]):
        name = package["name"]
        root = resolve_local(config_path, package.get("rootUri"))
        if not root.is_dir():
            raise ValueError("Resolved package root is not a directory: " + name)
        library = resolve_local(config_path, urllib.parse.urljoin(
            root.as_uri().rstrip("/") + "/", package.get("packageUri", "lib/")), strict=False)
        if not library.is_relative_to(root):
            raise ValueError("Resolved library escapes its package root: " + name)
        prefix = "full/package/" + name + "/"
        result[prefix + "@resolution"] = metadata_digest({
            "root": root.as_uri(), "library": library.as_uri(),
            "libraryPresent": library.is_dir(), "assetsPresent": (root / "assets").is_dir(),
            "fontsPresent": (root / "fonts").is_dir()})
        tree(library, prefix + "lib/")
        for filename in ("pubspec.yaml", "pubspec.lock", "pubspec_overrides.yaml"):
            path = root / filename
            if path.is_file():
                add(path, prefix + filename)
        # Covers all currently declared Java/core assets, actual re_editor
        # sources and asset-only packages such as cupertino_icons.
        tree(root / "assets", prefix + "assets/")
        tree(root / "fonts", prefix + "fonts/")

    lock = repo / "tools/spring_boot.lock.json"
    if not lock.is_file():
        raise ValueError("Spring Boot full-suite test lock is missing")
    add(lock, "full/test-data/tools/spring_boot.lock.json")
    tree(repo / "test/fixtures", "full/test-data/fixtures/")
    for label, raw_path in external_fonts:
        path = pathlib.Path(raw_path).resolve(strict=False)
        result["full/test-font/" + label + "/@presence"] = metadata_digest({
            "path": path.as_uri(), "present": path.is_file()})
        if path.is_file():
            add(path, "full/test-font/" + label + "/bytes")
    return result
