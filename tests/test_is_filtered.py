from pathlib import Path

import pytest
from click.testing import CliRunner

from code2prompt.main import cli
from code2prompt.utils.is_filtered import is_filtered


@pytest.mark.parametrize(
    "file_path, include_pattern, exclude_pattern, case_sensitive, expected",
    [
        (Path(".gitignore"), "", "**/.gitignore", False, False),
        (Path(".codetopromptrc"), "", "**/.codetopromptrc", False, False),
        (Path("README.md"), "", "", False, True),
        (Path("notes.txt"), "", "**/*.txt", False, False),
        (Path("file.txt"), "", "", False, True),
        (Path("file.py"), "*.py", "", False, True),
        (Path("file.txt"), "*.py", "", False, False),
        (Path("file.py"), "", "*.py", False, False),
        (Path("file.txt"), "", "*.py", False, True),
        (Path("file.py"), "*.py,*.txt", "test_*.py", False, True),
        (Path("test_file.py"), "*.py,*.txt", "test_*.py", False, False),
        (Path("File.PY"), "*.py", "", True, False),
        (Path("File.PY"), "*.py", "", False, True),
        (Path("test/file.py"), "**/test/*.py", "", False, True),
        (Path("src/file.py"), "**/test/*.py", "", False, False),
        (Path("file.txt"), "*.py,*.js,*.txt", "", False, True),
        (Path("file.md"), "*.py,*.js,*.txt", "", False, False),
        (Path("test_file.py"), "*.py", "test_*.py", False, False),
        (Path(".hidden_file"), "*", "", False, True),
        (Path("file_without_extension"), "", "*.*", False, True),
        (Path("deeply/nested/directory/file.txt"), "**/*.txt", "", False, True),
        (Path("file.txt.bak"), "", "*.bak", False, False),
        (Path("sub/.gitignore"), "", ".gitignore", False, False),
        (Path("sub/.gitignore.bak"), "", "**/.gitignore", False, True),
        (Path("sub/File.PY"), "*.PY", "", True, True),
        (Path("src/any.py"), "**", "", False, True),
        (Path("src/.env"), "", [".env", ".gitignore"], False, False),
        (Path("test/test.js"), "**/test/*.py", "", False, False),
        (Path("src/.gitignore"), "", r"**\.gitignore", False, False),
        (Path("src/.env.local"), "", "**/.env", False, True),
        (Path("src/test/a.js"), "", "**/test/**", False, False),
        (Path("src/test2/a.js"), "", "**/test/**", False, True),
        (Path("src/README.md"), "README.md", "", True, True),
        (Path("src/Readme.md"), "README.md", "", True, False),
        (Path("src/.Env"), "", ".env", True, True),
        (Path(".vscode/settings.json"), "", "**/.vscode/**", False, False),
        (Path(".git/config"), "**", "**/.git/**", False, False),
    ],
)
def test_is_filtered(
    file_path, include_pattern, exclude_pattern, case_sensitive, expected
):
    assert (
        is_filtered(file_path, include_pattern, exclude_pattern, case_sensitive)
        == expected
    )


def test_is_filtered_with_directories():
    assert is_filtered(Path("src/test"), "**/test", "", False)
    assert not is_filtered(Path("src/prod"), "**/test", "", False)


def test_is_filtered_empty_patterns():
    assert is_filtered(Path("any_file.txt"))


def test_is_filtered_case_sensitivity():
    assert not is_filtered(Path("File.TXT"), "*.txt", "", True)
    assert is_filtered(Path("File.TXT"), "*.txt", "", False)


def test_is_filtered_exclude_precedence():
    assert not is_filtered(Path("important_test.py"), "*.py", "*test*", False)


def test_path_patterns_start_at_the_selected_directory(tmp_path):
    root = tmp_path / "tests" / "project"
    path = root / "src" / "example.py"
    assert is_filtered(path, "src/*.py", "**/tests/**", root_path=root)
    assert not is_filtered(path, exclude_pattern=str(path), root_path=root)
    assert not is_filtered(path, exclude_pattern=r"src\*.py", root_path=root)


def test_config_excludes_dotfiles_in_root_and_subdirectories(tmp_path):
    config = tmp_path / ".code2promptrc"
    config.write_text('{"exclude": ".code2promptrc, .gitignore, **/.env, tests/*"}')
    (tmp_path / "tests").mkdir()
    (tmp_path / "tests" / "data.txt").write_text("excluded content")
    sub = tmp_path / "src"
    sub.mkdir()
    for folder in [tmp_path, sub]:
        (folder / ".gitignore").write_text("ignored.py")
        (folder / ".env").write_text("excluded content")
        (folder / ".gitignore.bak").write_text("retained content")
        (folder / "ignored.py").write_text("ignored content")

    output = tmp_path / "output.md"
    result = CliRunner().invoke(
        cli,
        [
            "--config",
            str(config),
            "--path",
            str(tmp_path),
            "--gitignore",
            str(tmp_path / ".gitignore"),
            "--output",
            str(output),
        ],
    )
    assert result.exit_code == 0, result.output
    content = output.read_text(encoding="utf-8")
    assert content.count("## File:") == 2
    assert content.count("retained content") == 2
    assert ".code2promptrc" not in content
    assert "excluded content" not in content
    assert "ignored content" not in content


def test_filter_with_syntax_map(tmp_path):
    (tmp_path / "file.py").write_text("print('hello')")
    (tmp_path / "file.txt").write_text("unrelated")
    result = CliRunner().invoke(
        cli,
        [
            "--path",
            str(tmp_path),
            "--filter",
            "*.py",
            "--syntax-map",
            "py:custom",
        ],
    )
    assert result.exit_code == 0, result.output
    assert "file.py" in result.output
    assert "file.txt" not in result.output
    assert "- Language: custom" in result.output
