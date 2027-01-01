import pytest
import tiktoken

from code2prompt.commands.generate import GenerateCommand
from code2prompt.config import Configuration
from code2prompt.utils.count_tokens import count_tokens
from code2prompt.utils.price_calculator import PriceModel, Provider, TokenPrices


@pytest.fixture
def byte_encoding(monkeypatch):
    # Use the real tokenizer without fetching vocabulary files during tests.
    encoding = tiktoken.Encoding(
        name="bytes",
        pat_str=r"(?s).",
        mergeable_ranks={bytes([i]): i for i in range(256)},
        special_tokens={"<|endoftext|>": 256, "<|fim_prefix|>": 257},
    )
    monkeypatch.setattr(tiktoken, "get_encoding", lambda name: encoding)
    return encoding


@pytest.mark.parametrize(
    "text",
    [
        "",
        "print('hello')",
        'stop = "<|endoftext|>"',
        "before <|fim_prefix|> after\n<|endoftext|>",
        'print("café <|endoftext|>")',
    ],
)
def test_count_tokens_treats_source_as_ordinary_text(byte_encoding, text, capsys):
    assert count_tokens(text, byte_encoding.name) == len(text.encode("utf-8"))
    assert capsys.readouterr().err == ""


def test_invalid_encoding_still_reports_an_error(monkeypatch, capsys):
    def unknown_encoding(name):
        raise ValueError(f"Unknown encoding {name}")

    monkeypatch.setattr(tiktoken, "get_encoding", unknown_encoding)
    assert count_tokens("source", "missing") == 0
    assert "Unknown encoding missing" in capsys.readouterr().err


def test_price_uses_generated_tokens_as_input(byte_encoding, monkeypatch, capsys):
    # The two rates deliberately differ, so swapping the counts changes the total.
    model = PriceModel(name="test", input_price=1, output_price=3)
    rates = TokenPrices(providers=[Provider(name="example", models=[model])])
    monkeypatch.setattr(
        "code2prompt.utils.display_price_table.load_token_prices", lambda: rates
    )
    monkeypatch.setenv("COLUMNS", "200")
    monkeypatch.delenv("FORCE_COLOR", raising=False)
    command = GenerateCommand(Configuration(price=True, output_tokens=7), None)
    text = "<|endoftext|>"
    command.display_token_count_and_price(text)
    out, err = capsys.readouterr()
    assert "Token count: 13" in err
    assert "Out | In" not in out
    assert "13 | 7" in out
    assert "$0.013000 | $0.021000" in out
    assert "$0.034000" in out
