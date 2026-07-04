import sys
import types
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent))

from content_generator import generate_tweets


class _FakeTextBlock:
    def __init__(self, text):
        self.type = "text"
        self.text = text


class _FakeResponse:
    def __init__(self, content):
        self.content = content


def _install_fake_anthropic(monkeypatch, response_text):
    fake_module = types.ModuleType("anthropic")

    class _FakeMessages:
        def create(self, **kwargs):
            self.last_kwargs = kwargs
            return _FakeResponse([_FakeTextBlock(response_text)])

    class _FakeClient:
        def __init__(self, api_key):
            self.api_key = api_key
            self.messages = _FakeMessages()

    fake_module.Anthropic = _FakeClient
    monkeypatch.setitem(sys.modules, "anthropic", fake_module)
    return fake_module


def test_generate_tweets_parses_json_array(monkeypatch):
    _install_fake_anthropic(monkeypatch, '["tweet one", "tweet two", "tweet three"]')

    tweets = generate_tweets(
        business_description="A SaaS for X",
        audience="developers",
        tone="casual",
        count=3,
        api_key="fake",
    )
    assert tweets == ["tweet one", "tweet two", "tweet three"]


def test_generate_tweets_rejects_non_array_response(monkeypatch):
    _install_fake_anthropic(monkeypatch, '"not an array"')

    try:
        generate_tweets("desc", "aud", "tone", 3, api_key="fake")
        assert False, "expected ValueError"
    except ValueError:
        pass


def test_generate_tweets_prompt_contains_business_context(monkeypatch):
    captured = {}
    fake_module = types.ModuleType("anthropic")

    class _FakeMessages:
        def create(self, **kwargs):
            captured.update(kwargs)
            return _FakeResponse([_FakeTextBlock('["tweet"]')])

    class _FakeClient:
        def __init__(self, api_key):
            self.messages = _FakeMessages()

    fake_module.Anthropic = _FakeClient
    monkeypatch.setitem(sys.modules, "anthropic", fake_module)

    generate_tweets(
        "A rocket-fuel startup", "space engineers", "excited", 2, api_key="fake",
        past_performance_notes="- \"prior post\" -> 99 likes",
    )
    user_message = captured["messages"][0]["content"]
    assert "A rocket-fuel startup" in user_message
    assert "space engineers" in user_message
    assert "prior post" in user_message
