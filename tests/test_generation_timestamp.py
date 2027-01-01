from datetime import datetime, timezone
from unittest.mock import patch

import pytest
from click.testing import CliRunner

from code2prompt.main import cli


@pytest.mark.parametrize(
    "args",
    [
        ["--add-timestamp"],
        ["generate", "--add-timestamp"],
        ["--add-timestamp", "generate"],
        ["--config", "options.json"],
    ],
)
def test_timestamp_is_opt_in_and_matches_the_clipboard(tmp_path, args, monkeypatch):
    monkeypatch.chdir(tmp_path)
    source = tmp_path / "sample.py"
    source.write_text("print('hello')")
    (tmp_path / "options.json").write_text('{"add_timestamp": true}')
    output = tmp_path / "prompt.md"
    options = ["--path", str(source), "--output", str(output)]
    runner = CliRunner()

    with patch("pyperclip.copy") as copy:
        default = runner.invoke(cli, options)
        assert default.exit_code == 0, default.output
        original = output.read_text(encoding="utf-8")
        assert original.startswith("# Table of Contents")
        result = runner.invoke(cli, args + options)
        assert result.exit_code == 0, result.output
        content = output.read_text(encoding="utf-8")
        header, body = content.split("\n\n", 1)
        datetime.strptime(header, "Generated at %Y-%m-%dT%H:%M:%S.%fZ")
        assert body == original
        assert copy.call_args[0][0] == content


def test_timestamp_is_counted_once_after_rendering_a_template(tmp_path):
    source = tmp_path / "example.txt"
    source.write_text("test")
    template = tmp_path / "template.j2"
    template.write_text("Rendered text")
    args = [
        "--path",
        str(source),
        "--add-timestamp",
        "--tokens",
        "--template",
        str(template),
    ]
    with patch("code2prompt.commands.generate.datetime") as clock, patch(
        "code2prompt.commands.generate.count_tokens", return_value=15
    ) as count, patch("pyperclip.copy") as copy:
        clock.now.return_value = datetime(
            2025, 10, 5, 2, 3, 4, 123000, tzinfo=timezone.utc
        )
        result = CliRunner().invoke(cli, args)
        assert result.exit_code == 0, result.output
        expected = "Generated at 2025-10-05T02:03:04.123Z\n\nRendered text"
        clock.now.assert_called_once_with(timezone.utc)
        assert expected in result.output
        count.assert_called_once_with(expected, "cl100k_base")
        copy.assert_called_once_with(expected)
