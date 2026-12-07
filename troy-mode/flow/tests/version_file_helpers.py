"""Shared fixtures for the R28 engine tests (tstack #149, the S7 contract sections 3, 6, and 7).

R28's version files are the language pack's build file (``pyproject.toml``'s ``version`` in
``[project]`` for Python, ``CMakeLists.txt``'s ``VERSION`` in ``project()`` for C/C++) and each
entry of ``[version] files`` in ``.troy-mode/config.toml``. These helpers write those files and
the config, and name the ``[version]`` PR's title and branch. Nothing here imports the engine.
"""

from __future__ import annotations

from typing import Optional, Sequence

from flow_helpers import EMAIL, ENVIRONMENT, Step, step

# The pattern of the contract's example entry (section 2), as TOML's literal string holds it.
INIT_PATH = "src/wordcount/__init__.py"
INIT_PATTERN = r'^__version__ = "(?P<version>[0-9]+\.[0-9]+\.[0-9]+)"$'
# A second kind of entry: a file whose only line is the version.
PLAIN_PATTERN = r"^(?P<version>[0-9]+\.[0-9]+\.[0-9]+)$"
INIT_ENTRY = (INIT_PATH, INIT_PATTERN)

PY_DEPENDENCIES = ("pyproject.toml", "environment.yml", "requirements*.lock")
CPP_DEPENDENCIES = ("CMakeLists.txt", "**/CMakeLists.txt", "cmake/**", "CMakePresets.json",
                    "environment.yml", "requirements*.lock", "requirements*.in")


def version_title(tag: str) -> str:
    """The ``[version]`` PR's title, for example ``[version] Raise the version to v0.2.0``."""
    return f"[version] Raise the version to {tag}"


def version_branch(tag: str) -> str:
    """The ``[version]`` PR's branch, for example ``troy-mode/version-v0.2.0``."""
    return f"troy-mode/version-{tag}"


def toml_list(items: Sequence[str]) -> str:
    """A TOML list of basic strings."""
    return "[" + ", ".join(f'"{item}"' for item in items) + "]"


def version_table(entries: Sequence[tuple]) -> str:
    """The ``[version]`` table with one ``files`` entry per ``(path, pattern)`` pair.

    Args:
        entries: ``(path, pattern)`` pairs in config order; the patterns go into TOML literal
            strings, so they hold no ``'``.

    Returns:
        The TOML text, ending with a newline.
    """
    lines = [f"  {{ path = \"{path}\", pattern = '{pattern}' }}," for path, pattern in entries]
    return "[version]\nfiles = [\n" + "\n".join(lines) + ("\n" if lines else "") + "]\n"


def project_config(lang: Optional[str] = "python", entries: Optional[Sequence[tuple]] = None,
                   tests: Sequence[str] = (), comment: str = "") -> str:
    """A project config that troy-check accepts, with the language pack's dependency patterns.

    Args:
        lang: ``python``, ``cpp``, or None for no ``[lang]`` table.
        entries: The ``[version] files`` entries, or None for no ``[version]`` table.
        tests: More ``[paths] tests`` patterns.
        comment: A comment line's text, written at the top as ``# <comment>``, or "".

    Returns:
        The TOML text.
    """
    deps = CPP_DEPENDENCIES if lang == "cpp" else PY_DEPENDENCIES
    text = (f"# {comment}\n" if comment else "") + (
        f'[identity]\ncommit_email = "{EMAIL}"\n\n'
        f"[paths]\ndependencies = {toml_list(deps)}\n"
        f'lock = ["requirements*.lock"]\n'
        + (f"tests = {toml_list(tests)}\n" if tests else "")
        + '\n[attribution]\nmode = "strict"\n')
    if lang == "python":
        text += (f'\n[lang]\nname = "python"\nsource_roots = ["src"]\n'
                 f'environment = "{ENVIRONMENT}"\nseries = ["."]\n')
    elif lang == "cpp":
        text += (f'\n[lang]\nname = "cpp"\ninclude_dirs = ["include", "src"]\n'
                 f'environment = "{ENVIRONMENT}"\nseries = ["."]\n')
    if entries is not None:
        text += "\n" + version_table(entries)
    return text


def pyproject(version: str, name: str = "wordcount") -> str:
    """A ``pyproject.toml`` whose ``[project]`` table holds the version, as ``base_files``'s."""
    return f'[project]\nname = "{name}"\nversion = "{version}"\n'


def init_text(version: str) -> str:
    """A package ``__init__.py`` whose ``__version__`` line holds the version."""
    return f'"""Counts words."""\n\n__version__ = "{version}"\n'


def cmake_one_line(version: Optional[str]) -> str:
    """A top ``CMakeLists.txt`` whose ``project()`` is one line, with ``VERSION`` or without."""
    words = f" VERSION {version}" if version else ""
    return ("cmake_minimum_required(VERSION 3.25)\n"
            f"project(textstats{words} LANGUAGES C CXX)\n"
            "add_subdirectory(src)\n")


def cmake_multi_line(version: str) -> str:
    """A top ``CMakeLists.txt`` whose ``project(`` command runs over three lines."""
    return ("cmake_minimum_required(VERSION 3.25)\n"
            "project(textstats\n"
            f"  VERSION {version}\n"
            "  LANGUAGES C CXX)\n"
            "add_subdirectory(src)\n")


def version_step(tag: str, files: dict, pr: Optional[int] = None) -> Step:
    """A merged ``[version] Raise the version to <tag>`` PR, as a rebase or (with ``pr``) a
    squash leaves it on ``main``.

    Args:
        tag: For example ``v0.2.0``.
        files: The version files it changes, mapped to their new content.
        pr: The PR number for a squash subject ending `` (#<pr>)``, or None.

    Returns:
        The step.
    """
    return step(version_title(tag) + (f" (#{pr})" if pr is not None else ""), files)
