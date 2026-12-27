import json
import urllib.error
import urllib.request
from dataclasses import dataclass


@dataclass(frozen=True)
class ReleaseAlert:
    repo: str
    tag: str
    name: str
    published_at: str
    url: str
    previous_tag: str | None = None


def format_alert_message(alert: ReleaseAlert) -> str:
    transition = (
        f"{alert.previous_tag} -> {alert.tag}"
        if alert.previous_tag
        else f"new -> {alert.tag}"
    )
    lines = [
        f"ALERT [{transition}]",
        f"Repo:      {alert.repo}",
        f"Release:   {alert.name} ({alert.tag})",
        f"Published: {alert.published_at}",
        f"URL:       {alert.url}",
    ]
    return "\n".join(lines)


def build_webhook_payload(alert: ReleaseAlert, provider: str) -> dict:
    message = format_alert_message(alert)
    normalized = provider.strip().lower()
    if normalized == "discord":
        return {"content": message}
    if normalized == "slack":
        return {"text": message}
    raise ValueError(f"Unsupported webhook provider: {provider}")


def send_webhook(
    webhook_url: str,
    alert: ReleaseAlert,
    provider: str = "slack",
    timeout: float = 10.0,
) -> None:
    payload = build_webhook_payload(alert, provider)
    body = json.dumps(payload).encode("utf-8")
    request = urllib.request.Request(
        webhook_url,
        data=body,
        headers={
            "Content-Type": "application/json",
            "User-Agent": "RepoPulse-Learner",
        },
        method="POST",
    )
    with urllib.request.urlopen(request, timeout=timeout) as response:
        status = getattr(response, "status", response.getcode())
        if status < 200 or status >= 300:
            raise RuntimeError(f"Webhook returned HTTP {status}")


def deliver_alert(
    alert: ReleaseAlert,
    dry_run: bool = True,
    webhook_url: str | None = None,
    provider: str = "slack",
    timeout: float = 10.0,
) -> str:
    message = format_alert_message(alert)
    if dry_run or not webhook_url:
        print(message)
        return message

    try:
        send_webhook(webhook_url, alert, provider=provider, timeout=timeout)
    except (urllib.error.HTTPError, urllib.error.URLError, TimeoutError, RuntimeError) as exc:
        print(f"Webhook delivery failed ({exc}); falling back to stdout:")
        print(message)
    return message
