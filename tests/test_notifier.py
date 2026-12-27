import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

import notifier  # noqa: E402
from notifier import ReleaseAlert, build_webhook_payload, deliver_alert  # noqa: E402


def sample_alert() -> ReleaseAlert:
    return ReleaseAlert(
        repo="psf/requests",
        tag="v2.34.2",
        name="v2.34.2",
        published_at="2026-05-14T19:27:15Z",
        url="https://github.com/psf/requests/releases/tag/v2.34.2",
        previous_tag="v2.34.1",
    )


def test_webhook_payload_shapes():
    alert = sample_alert()
    assert "content" in build_webhook_payload(alert, "discord")
    assert "text" in build_webhook_payload(alert, "slack")


def test_dry_run_skips_network(monkeypatch, capsys):
    def fail_urlopen(*args, **kwargs):
        raise AssertionError("urlopen should not be called in dry-run mode")

    monkeypatch.setattr(notifier.urllib.request, "urlopen", fail_urlopen)

    deliver_alert(
        sample_alert(),
        dry_run=True,
        webhook_url="https://hooks.slack.com/services/test",
        provider="slack",
    )
    out = capsys.readouterr().out
    assert "ALERT [v2.34.1 -> v2.34.2]" in out


def test_webhook_posts_json_with_timeout(monkeypatch):
    captured = {}

    # In tests/test_notifier.py (inside DummyResponse)
    class DummyResponse:
        status = 204

        def getcode(self):
            return self.status

        def __enter__(self):
            return self

        def __exit__(self, *args):
            return False


    def fake_urlopen(request, timeout=10.0):
        captured["url"] = request.full_url
        captured["timeout"] = timeout
        captured["body"] = json.loads(request.data.decode("utf-8"))
        return DummyResponse()

    monkeypatch.setattr(notifier.urllib.request, "urlopen", fake_urlopen)

    deliver_alert(
        sample_alert(),
        dry_run=False,
        webhook_url="https://discord.com/api/webhooks/123/abc",
        provider="discord",
        timeout=3.5,
    )

    assert captured["url"] == "https://discord.com/api/webhooks/123/abc"
    assert captured["timeout"] == 3.5
    assert "psf/requests" in captured["body"]["content"]


def test_timeout_falls_back_to_stdout(monkeypatch, capsys):
    def slow_urlopen(*args, **kwargs):
        raise TimeoutError("timed out")

    monkeypatch.setattr(notifier.urllib.request, "urlopen", slow_urlopen)

    deliver_alert(
        sample_alert(),
        dry_run=False,
        webhook_url="https://hooks.slack.com/services/test",
        provider="slack",
        timeout=1.0,
    )
    out = capsys.readouterr().out
    assert "Webhook delivery failed (timed out)" in out
    assert "ALERT [v2.34.1 -> v2.34.2]" in out
