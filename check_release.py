import argparse
import json
import sys
import urllib.error
import urllib.request
from pathlib import Path

from state_store import evaluate_release_state, load_state, save_state


def fetch_latest_release(repo: str) -> dict:
    url = f"https://api.github.com/repos/{repo}/releases/latest"
    request = urllib.request.Request(
        url,
        headers={
            "Accept": "application/vnd.github+json",
            "User-Agent": "RepoPulse-Learner",
        },
    )
    with urllib.request.urlopen(request, timeout=10) as response:
        payload = response.read().decode("utf-8")
        return json.loads(payload)


def parse_args(argv: list[str]) -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Check latest GitHub release.")
    parser.add_argument(
        "repo",
        nargs="?",
        default="psf/requests",
        help="Target repository in owner/repo format",
    )
    parser.add_argument(
        "--state",
        type=Path,
        default=Path("state.json"),
        help="Path to JSON state file",
    )
    return parser.parse_args(argv)


def main(argv: list[str] | None = None) -> int:
    args = parse_args(sys.argv[1:] if argv is None else argv)
    repo = args.repo

    try:
        release = fetch_latest_release(repo)
    except urllib.error.HTTPError as exc:
        if exc.code == 404:
            print(f"No published latest release found for {repo} (HTTP 404)")
        else:
            print(f"GitHub API error for {repo}: HTTP {exc.code}")
        return 1
    except urllib.error.URLError as exc:
        print(f"Network error for {repo}: {exc.reason}")
        return 1

    tag = release.get("tag_name", "unknown")
    name = release.get("name") or "(no title)"
    published_at = release.get("published_at", "unknown")
    html_url = release.get("html_url", "")

    state = load_state(args.state)
    should_alert, previous_tag = evaluate_release_state(state, repo, tag)

    if not should_alert:
        print(f"No new release for {repo} (still at {tag})")
        return 0

    save_state(args.state, state)
    transition = f"{previous_tag} -> {tag}" if previous_tag else f"new -> {tag}"
    print(f"ALERT [{transition}]")
    print(f"Repo:      {repo}")
    print(f"Release:   {name} ({tag})")
    print(f"Published: {published_at}")
    print(f"URL:       {html_url}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
