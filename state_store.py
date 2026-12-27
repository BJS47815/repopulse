import json
from pathlib import Path


def load_state(state_path: Path) -> dict[str, str]:
    """Load a {repo: last_seen_tag} mapping from disk."""
    if not state_path.exists():
        return {}
    raw = state_path.read_text(encoding="utf-8").strip()
    if not raw:
        return {}
    data = json.loads(raw)
    if not isinstance(data, dict):
        raise ValueError("State file must contain a JSON object.")
    return {str(k): str(v) for k, v in data.items()}


def save_state(state_path: Path, state: dict[str, str]) -> None:
    """Atomically write {repo: last_seen_tag} state to disk."""
    state_path.parent.mkdir(parents=True, exist_ok=True)
    temp_path = state_path.with_suffix(f"{state_path.suffix}.tmp")
    temp_path.write_text(
        json.dumps(state, indent=2, sort_keys=True) + "\n",
        encoding="utf-8",
    )
    temp_path.replace(state_path)


def evaluate_release_state(
    state: dict[str, str],
    repo: str,
    tag: str,
) -> tuple[bool, str | None]:
    """Return (should_alert, previous_tag) and update state in place."""
    previous_tag = state.get(repo)
    if previous_tag == tag:
        return False, previous_tag
    state[repo] = tag
    return True, previous_tag
