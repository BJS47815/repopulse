# Loads Python built-ins so you don't need third-party packages yet: 
# JSON parsing, command-line arguments, HTTP/network errors, and HTTP requests.

import json
import sys
import urllib.error
import urllib.request

# Defines a reusable function expecting a owner/repo string 
# and returning a parsed JSON dictionary.
def fetch_latest_release(repo: str) -> dict:
    # Builds the GitHub REST endpoint for the repo’s newest published release.
    url = f"https://api.github.com/repos/{repo}/releases/latest"

    # Attaches required headers. 
    # GitHub’s API rejects requests without a User-Agent header, 
    # and Accept pins the API response format.
    request = urllib.request.Request(
        url,
        headers={
            "Accept": "application/vnd.github+json",
            "User-Agent": "RepoPulse-Learner",
        },
    )
    # Opens the connection with a 10-second timeout 
    # (so a hung network call can't freeze your script forever) 
    # and auto-closes the socket when done.
    with urllib.request.urlopen(request, timeout=10) as response:
        
        # Reads raw bytes, decodes UTF-8 text, and converts JSON into a Python dict.
        payload = response.read().decode("utf=8")
        return json.loads(payload)

# Returns an exit code (0 = success, 1 = failure), 
# which is how shells and CI pipelines know whether a script passed.
def main() -> int:

    # Reads the first argument after the script name, 
    # falling back to psf/requests if you didn't pass one.
    repo = sys.argv[1] if len(sys.argv) > 1 else "psf/requests"
    try:
        release = fetch_latest_release(repo)

    # Catches HTTP status failures (like 404 if a repo has no releases) 
    # and connection errors cleanly instead of dumping a raw traceback.    
    except urllib.error.HTTPError as exc:
        print(f"GitHub API error for {repo}: HTTP {exc.code}")
        return 1
    except urllib.error.URLError as exc:
        print(f"Network error for {repo}: {exc.reason}")
        return 1

    # Safely reads keys with defaults so missing fields don't crash the script.
    tag = release.get("tag_name", "unknown")
    name = release.get("name") or "(no title)"
    published_at = release.get("published_at", "unknown")
    html_url = release.get("html_url", "")

    # Outputs a clean human-readable summary.
    print(f"Repo:      {repo}")
    print(f"Release:   {name} ({tag})")
    print(f"Published: {published_at}")
    print(f"URL:       {html_url}")
    return 0

# Ensures main() only runs when you execute the file directly, 
# not if another file imports fetch_latest_release later for unit tests.
if __name__ == "__main__":
    raise SystemExit(main())