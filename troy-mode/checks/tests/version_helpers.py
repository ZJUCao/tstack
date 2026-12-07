"""Builders for the tests of R28, the ``[version]`` PR (step S7 contract sections 1 to 5).

The functions here only build strings: configs with a language pack's ``[lang]`` table and a
``[version] files`` table, and the text of version files (``pyproject.toml``,
``CMakeLists.txt``, a package's ``__init__.py``, a ``VERSION`` file). They never touch git and
never import troy-check.
"""

from __future__ import annotations

import json
from typing import Iterable, Mapping, Optional, Sequence, Tuple

from builders import make_config

# The language packs' path patterns (troy-mode/lang/<pack>/config.toml), so pyproject.toml and
# CMakeLists.txt are dependency files as in a real project (R16).
PY_PATHS = {
    "tests": ["**/test_*.py", "**/*_test.py", "**/conftest.py"],
    "dependencies": ["pyproject.toml", "environment.yml", "requirements*.lock"],
    "lock": ["requirements*.lock"],
}
CPP_PATHS = {
    "config": [".clang-format", ".clang-tidy", "include/troy/not_implemented.h"],
    "tests": ["**/*_test.cc", "**/*_test.cpp"],
    "dependencies": ["CMakeLists.txt", "**/CMakeLists.txt", "cmake/**", "CMakePresets.json",
                     "environment.yml", "requirements*.lock", "requirements*.in"],
    "lock": ["requirements*.lock"],
}
LANG_TABLES = {
    "python": '[lang]\nname = "python"\nsource_roots = ["src"]\n',
    "cpp": '[lang]\nname = "cpp"\ninclude_dirs = ["include", "src"]\n',
}
LANG_PATHS = {"python": PY_PATHS, "cpp": CPP_PATHS}

INIT = "src/wordcount/__init__.py"
INIT_PATTERN = r'^__version__ = "(?P<version>[0-9]+\.[0-9]+\.[0-9]+)"$'
# A pattern whose group takes any text, so the file's version may be no X.Y.Z at all.
LOOSE_INIT_PATTERN = r'^__version__ = "(?P<version>[^"]+)"$'
VERSION_FILE = "VERSION"
PLAIN_PATTERN = r"^(?P<version>[0-9]+\.[0-9]+\.[0-9]+)$"
PACKAGE_JSON = "web/package.json"
# Found by re.search in the middle of an indented line.
PACKAGE_PATTERN = r'"version": "(?P<version>[0-9]+\.[0-9]+\.[0-9]+)"'
PYPROJECT = "pyproject.toml"
CMAKELISTS = "CMakeLists.txt"

Entry = Tuple[str, str]


def raise_title(tag: str) -> str:
    """The ``[version]`` PR's title, ``[version] Raise the version to <tag>``."""
    return f"[version] Raise the version to {tag}"


def release_title(tag: str) -> str:
    """A release PR's title, ``[docs] Release <tag>``."""
    return f"[docs] Release {tag}"


def entry(path: str, pattern: str) -> str:
    """One ``[version] files`` entry as a TOML inline table; the pattern is a literal string."""
    if "'" in pattern:
        raise ValueError("a literal TOML string cannot hold a single quote")
    return "{ path = %s, pattern = '%s' }" % (json.dumps(path), pattern)


def version_table(entries: Iterable[Entry]) -> str:
    """The ``[version]`` table with ``files`` holding the given (path, pattern) entries."""
    return "[version]\nfiles = [" + ", ".join(entry(p, pat) for p, pat in entries) + "]\n"


def config(lang: Optional[str] = None, files: Optional[Sequence[Entry]] = None,
           paths: Optional[Mapping[str, Sequence[str]]] = None) -> str:
    """A project's config: identity, the pack's paths and ``[lang]``, and ``[version] files``.

    Args:
        lang: ``python``, ``cpp``, or None for no ``[lang]`` table.
        files: The ``[version] files`` entries, or None for no ``[version]`` table.
        paths: ``[paths]`` patterns; by default the pack's, or none without a pack.

    Returns:
        The TOML text.
    """
    if paths is None and lang is not None:
        paths = LANG_PATHS[lang]
    parts = []
    if lang is not None:
        parts.append(LANG_TABLES[lang])
    if files is not None:
        parts.append(version_table(files))
    return make_config(paths=paths, extra="\n".join(parts))


PY_CONFIG = config("python")
CPP_CONFIG = config("cpp")
PY_INIT_CONFIG = config("python", [(INIT, INIT_PATTERN)])

_PYPROJECT = (
    '[build-system]\nrequires = ["hatchling>=1.25"]\nbuild-backend = "hatchling.build"\n\n'
    '{header}\nname = "wordcount"\n{version_line}requires-python = ">=3.13"\n'
    "dependencies = [{deps}]\n\n"
    '[tool.hatch.build.targets.wheel]\npackages = ["src/wordcount"]\n{tail}'
)


def pyproject(version: Optional[str] = "0.1.0", deps: str = "", header: str = "[project]",
              version_line: Optional[str] = None, tail: str = "") -> str:
    """A ``pyproject.toml`` whose ``[project]`` table holds ``version = "<version>"``.

    Args:
        version: The version, or None for no version line in ``[project]``.
        deps: The text inside ``dependencies = [...]``.
        header: The ``[project]`` header line as written.
        version_line: The whole version line as written, in place of the standard one.
        tail: Text appended after the last table, such as a ``[tool.x]`` table.

    Returns:
        The file's text, LF line endings.
    """
    if version_line is None:
        version_line = "" if version is None else f'version = "{version}"'
    line = version_line + "\n" if version_line else ""
    return _PYPROJECT.format(header=header, version_line=line, deps=deps, tail=tail)


def cmake(project_line: Optional[str] = "project(textstats VERSION 0.1.0 LANGUAGES C CXX)",
          minimum: str = "cmake_minimum_required(VERSION 3.28)", after: str = "") -> str:
    """A top ``CMakeLists.txt`` with the pack's three lines and one executable.

    Args:
        project_line: The ``project()`` command, over one or several lines.
        minimum: The ``cmake_minimum_required`` line.
        after: Lines added at the end.

    Returns:
        The file's text, LF line endings.
    """
    return (f"{minimum}\n{project_line}\ninclude(cmake/troy.cmake)\n\n"
            f"add_executable(textstats src/main.cc)\n{after}")


def one_line(version: Optional[str] = "0.1.0") -> str:
    """``CMakeLists.txt`` with ``project(textstats VERSION <v> LANGUAGES C CXX)`` on one line."""
    if version is None:
        return cmake("project(textstats LANGUAGES C CXX)")
    return cmake(f"project(textstats VERSION {version} LANGUAGES C CXX)")


def multi_line(version: str = "0.1.0", languages: str = "C CXX") -> str:
    """``CMakeLists.txt`` whose ``project()`` runs over three lines, ``VERSION`` on the second."""
    return cmake(f"project(textstats\n  VERSION {version}\n  LANGUAGES {languages})")


def init_file(version: str = "0.1.0", newline: str = "\n") -> str:
    """A package's ``__init__.py`` with ``__version__ = "<version>"``."""
    return newline.join(['"""wordcount counts words."""', "", f'__version__ = "{version}"', ""])


def package_json(version: str = "0.1.0") -> str:
    """A ``package.json`` with an indented ``"version"`` line."""
    return '{\n  "name": "wordcount-web",\n  "version": "%s",\n  "private": true\n}\n' % version
