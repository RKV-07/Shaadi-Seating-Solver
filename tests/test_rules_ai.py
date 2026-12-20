"""POST /rules/parse: plain words to proposed rules. Bedrock is faked, so these run offline and free."""
import json
from types import SimpleNamespace

import pytest

import rules_ai
from test_api import call, wedding  # noqa: F401  (pytest fixtures)

WISHES = "Mamaji and Chachaji haven't spoken since 2019. Nani must sit near a heater."


class FakeClaude:
    """Stands in for AnthropicBedrockMantle: records the request, returns a canned reply."""

    def __init__(self, reply=None, stop_reason="end_turn", error=None):
        self.reply, self.stop_reason, self.error, self.sent = reply, stop_reason, error, None
        self.messages = self

    def create(self, **request):
        self.sent = request
        if self.error:
            raise self.error
        text = json.dumps(self.reply) if self.reply is not None else ""
        return SimpleNamespace(stop_reason=self.stop_reason, _request_id="req_test",
                               content=[SimpleNamespace(type="text", text=text)])


@pytest.fixture
def claude(monkeypatch):
    """Turn on the Bedrock path with a fake client; returns a function that installs a reply."""
    monkeypatch.setenv("BEDROCK_MODEL_ID", "anthropic.claude-opus-5-5")

    def install(fake):
        monkeypatch.setattr(rules_ai, "_client", fake)
        return fake
    yield install


def test_keywords_when_no_model_is_configured(wedding, monkeypatch):
    monkeypatch.delenv("BEDROCK_MODEL_ID", raising=False)
    status, reply = wedding("POST", "/rules/parse", {"text": WISHES})
    assert status == 200 and reply["parser"] == "keywords" and "notice" not in reply
    assert [(r["type"], r["groupIds"], r["tag"], r["hard"]) for r in reply["rules"]] == [
        ("APART", ["g_mama", "g_chacha"], None, True),
        ("NEAR", ["solo_nani"], "heater", True),
    ]
    assert reply["unread"] == []


def test_one_rule_per_line_stays_separate(wedding, monkeypatch):
    monkeypatch.delenv("BEDROCK_MODEL_ID", raising=False)
    _, reply = wedding("POST", "/rules/parse", {"text": "Mamaji and Chachaji are not talking\nNani near the heater"})
    assert len(reply["rules"]) == 2


def test_claude_request_is_locked_to_this_wedding(wedding, claude):
    fake = claude(FakeClaude({"rules": [
        {"type": "APART", "groupIds": ["g_mama", "g_chacha"], "tag": None, "hard": True,
         "sourceText": "Mamaji and Chachaji haven't spoken since 2019"},
        {"type": "NEAR", "groupIds": ["solo_nani"], "tag": "heater", "hard": True,
         "sourceText": "Nani must sit near a heater"},
    ], "unread": []}))
    status, reply = wedding("POST", "/rules/parse", {"text": WISHES})
    assert status == 200 and reply["parser"] == "claude"
    assert [r["type"] for r in reply["rules"]] == ["APART", "NEAR"]
    assert all(r["confirmed"] is False for r in reply["rules"])  # Priya still has to confirm

    sent = fake.sent
    assert sent["model"] == "anthropic.claude-opus-5-5"
    assert sent["output_config"]["effort"] == "low"
    rule = sent["output_config"]["format"]["schema"]["properties"]["rules"]["items"]["properties"]
    assert set(rule["groupIds"]["items"]["enum"]) == {"g_mama", "g_chacha", "solo_nani"}
    assert rule["tag"]["anyOf"][0]["enum"] == ["heater", "near_gate"]
    assert f"<wishes>\n{WISHES}\n</wishes>" in sent["messages"][0]["content"]  # the wishes are fenced as data


def test_rules_our_engine_cannot_use_become_unread(wedding, claude):
    claude(FakeClaude({"rules": [
        {"type": "APART", "groupIds": ["g_mama"], "tag": None, "hard": True, "sourceText": "Mama apart"},
        {"type": "NEAR", "groupIds": ["g_mama"], "tag": None, "hard": False, "sourceText": "Mama near the stage"},
        {"type": "TOGETHER", "groupIds": ["g_mama", "g_ghost"], "tag": None, "hard": False, "sourceText": "with the ghosts"},
        {"type": "ACCESSIBLE", "groupIds": ["solo_nani"], "tag": "heater", "hard": True, "sourceText": "Nani's walker"},
    ], "unread": ["Seat the DJ far away"]}))
    _, reply = wedding("POST", "/rules/parse", {"text": "whatever"})
    assert reply["rules"] == [{"type": "ACCESSIBLE", "groupIds": ["solo_nani"], "tag": None, "hard": True,
                               "sourceText": "Nani's walker", "confirmed": False}]
    assert reply["unread"] == ["Seat the DJ far away", "Mama apart", "Mama near the stage", "with the ghosts"]


@pytest.mark.parametrize("fake", [
    FakeClaude(stop_reason="refusal"),
    FakeClaude(error=TimeoutError("slow")),
])
def test_falls_back_to_keywords_when_claude_cannot_answer(wedding, claude, fake):
    claude(fake)
    status, reply = wedding("POST", "/rules/parse", {"text": WISHES})
    assert status == 200 and reply["parser"] == "keywords" and "notice" in reply
    assert len(reply["rules"]) == 2


def test_proposals_can_be_saved_as_they_are(wedding, monkeypatch):
    monkeypatch.delenv("BEDROCK_MODEL_ID", raising=False)
    _, reply = wedding("POST", "/rules/parse", {"text": WISHES})
    status, saved = wedding("PUT", "/rules", {"rules": reply["rules"]})
    assert status == 200 and all(r["confirmed"] for r in saved["rules"])


@pytest.mark.parametrize("body", [{}, {"text": "   "}, {"text": 5}, {"text": "x" * 2001}])
def test_bad_text_is_refused(wedding, body):
    assert wedding("POST", "/rules/parse", body)[0] == 400


def test_needs_guests_and_the_token(call):
    _, made = call("POST", "/events", {"name": "X"})
    path = f"/events/{made['eventId']}/rules/parse"
    assert call("POST", path, {"text": WISHES})[0] == 401
    status, reply = call("POST", path, {"text": WISHES}, made["editToken"])
    assert status == 400 and "guests" in reply["error"]
