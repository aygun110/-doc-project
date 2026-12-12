import os
import shutil
import subprocess
import sys

from pathlib import Path

import pytest


PROJECT_ROOT = Path(__file__).resolve().parent.parent


def copy_project(tmp_path):
    """Создает временную копию проекта."""

    destination = tmp_path / "doc-project"

    shutil.copytree(
        PROJECT_ROOT,
        destination,
        ignore=shutil.ignore_patterns(
            ".venv",
            ".git",
            ".pytest_cache",
            "__pycache__",
            "site",
            ".DS_Store"
        )
    )

    return destination


def run_build(project_dir, strict=True):
    """Запускает сборку MkDocs."""

    command = [
        sys.executable,
        "-m",
        "mkdocs",
        "build"
    ]

    if strict:
        command.append("--strict")

    return subprocess.run(
        command,
        cwd=project_dir,
        capture_output=True,
        env={**os.environ, "PYTHONIOENCODING": "utf-8"},
        text=True,
        encoding="utf-8"
    )


def test_valid_strict_build(tmp_path):
    """Корректный комплект успешно собирается."""

    project = copy_project(tmp_path)

    result = run_build(project)

    assert result.returncode == 0, (
        result.stdout + result.stderr
    )

    assert "Формальных нарушений не обнаружено" in result.stdout

    assert (
        project / "site" / "traceability" / "index.html"
    ).is_file()

    assert (
        project / "site" / "quality-report" / "index.html"
    ).is_file()


@pytest.mark.parametrize(
    "file_name, original, replacement, code, identifier",
    [
        ("pz.md", "**Связи с требованиями:** ФТ-3.5.",
         "**Связи с требованиями:**", "MISSING_DESIGN", "ФТ-3.5"),
        ("pmi.md", "Требование ТЗ ФТ-1.1.",
         "Требование ТЗ ФТ-99.9.", "UNKNOWN_REQUIREMENT", "ФТ-99.9")
    ]
)
def test_invalid_strict_build(
    tmp_path, file_name, original, replacement, code, identifier
):
    """Строгая сборка блокируется при нарушении."""

    project = copy_project(tmp_path)
    path = project / "docs" / file_name
    text = path.read_text(encoding="utf-8-sig")

    assert text.count(original) == 1
    modified = text.replace(original, replacement, 1)

    path.write_text(modified, encoding="utf-8")

    result = run_build(project)

    output = result.stdout + result.stderr

    assert result.returncode != 0

    assert code in output
    assert identifier in output