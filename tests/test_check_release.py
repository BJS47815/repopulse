import io
import json
import sys
from pathlib import Path
import urllib.error

# Ensure the project root is importable when running `pytest`
ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

import check_release  # noqa: E402

# Mimics the .read() and with ... as response: behavior of urllib.request.urlopen.
class FakeResponse:
    """Stand-in for urllib's context-managed HTTP response."""

    def __init__(self, payload: dict, status: int = 200):
        self._raw = json.dumps(payload).encode("utf-8")
        self.status = status

    def read(self) -> bytes:
        return self._raw

    def __enter__(self):
        return self

    def __exit__(self, exc_type, exc, tb):
        return False


def test_fetch_latest_release_parses_json(monkeypatch):
    sample = {
        "tag_name": "v2.34.2",
        "name": "v2.34.2",
        "published_at": "2026-05-14T19:27:15Z",
        "html_url": "https://github.com/psf/requests/releases/tag/v2.34.2",
    }

    def fake_urlopen(request, timeout=10):
        assert request.full_url == "https://api.github.com/repos/psf/requests/releases/latest"
        assert request.headers["User-agent"] == "RepoPulse-Learner"
        assert timeout == 10
        return FakeResponse(sample)

    # Temporarily swaps urlopen (and sys.argv) only for the duration of one test, then restores the real function automatically.
    monkeypatch.setattr(check_release.urllib.request, "urlopen", fake_urlopen)

    result = check_release.fetch_latest_release("psf/requests")
    assert result["tag_name"] == "v2.34.2"
    assert result["html_url"].endswith("/v2.34.2")


# In tests/test_check_release.py
def test_main_prints_summary_and_returns_zero(monkeypatch, capsys, tmp_path):
    sample = {
        "tag_name": "v1.0.0",
        "name": "First Release",
        "published_at": "2026-01-01T00:00:00Z",
        "html_url": "https://example.invalid/release",
    }
    state_file = tmp_path / "state.json"

    monkeypatch.setattr(
        check_release.urllib.request,
        "urlopen",
        lambda request, timeout=10: FakeResponse(sample),
    )
    monkeypatch.setattr(
        sys,
        "argv",
        ["check_release.py", "demo/repo", "--state", str(state_file)],
    )

    exit_code = check_release.main()
    captured = capsys.readouterr()

    assert exit_code == 0
    assert "Repo:      demo/repo" in captured.out
    assert "Release:   First Release (v1.0.0)" in captured.out


def test_main_handles_http_404(monkeypatch, capsys):
    def fake_urlopen(request, timeout=10):
        raise urllib.error.HTTPError(
            url=request.full_url,
            code=404,
            msg="Not Found",
            hdrs=None,
            fp=io.BytesIO(b'{"message":"Not Found"}'),
        )

    monkeypatch.setattr(check_release.urllib.request, "urlopen", fake_urlopen)
    monkeypatch.setattr(sys, "argv", ["check_release.py", "python/cpython"])

    exit_code = check_release.main()
    captured = capsys.readouterr()

    assert exit_code == 1
    assert "HTTP 404" in captured.out
