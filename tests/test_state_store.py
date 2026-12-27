import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from state_store import evaluate_release_state, load_state, save_state  # noqa: E402


def test_load_missing_state_returns_empty_dict(tmp_path):
    assert load_state(tmp_path / "missing.json") == {}


def test_save_and_reload_state_roundtrip(tmp_path):
    state_file = tmp_path / "state.json"
    save_state(state_file, {"psf/requests": "v2.34.2"})

    loaded = load_state(state_file)
    assert loaded == {"psf/requests": "v2.34.2"}


def test_evaluate_release_state_is_idempotent():
    state: dict[str, str] = {}

    should_alert, prev = evaluate_release_state(state, "psf/requests", "v2.34.2")
    assert should_alert is True
    assert prev is None

    should_alert_again, prev_again = evaluate_release_state(state, "psf/requests", "v2.34.2")
    assert should_alert_again is False
    assert prev_again == "v2.34.2"

    should_alert_upgrade, prev_upgrade = evaluate_release_state(state, "psf/requests", "v2.35.0")
    assert should_alert_upgrade is True
    assert prev_upgrade == "v2.34.2"
