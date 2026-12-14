"""Configure Pages, validate batches, publish feeds, or check the deployed copy."""

import argparse
import base64
import json
import re
import subprocess
from datetime import date, datetime
from pathlib import Path
from urllib.parse import urlsplit
from zoneinfo import ZoneInfo

SHANGHAI = ZoneInfo("Asia/Shanghai")
EDITIONS = {"distillation": "news", "industry": "news", "events": "events"}
NEWS_FIELDS = {"title": 160, "source": 80, "summaryZh": 180, "summaryEn": 280, "whyItMattersZh": 180}
EVENT_FIELDS = {"title": 160, "city": 60, "location": 160, "organizer": 120, "summary": 300}


def timestamp(value):
    if not isinstance(value, str):
        raise ValueError("Expected an ISO timestamp with a time zone")
    parsed = datetime.fromisoformat(value)
    if parsed.utcoffset() is None:
        raise ValueError("Expected an ISO timestamp with a time zone")
    return parsed.astimezone(SHANGHAI)


def public_url(value):
    if not isinstance(value, str) or re.search(r"[\s\x00-\x1f]", value):
        raise ValueError("Expected a public source URL")
    parsed = urlsplit(value)
    host = parsed.hostname or ""
    labels = host.rstrip(".").split(".")
    if (parsed.scheme not in {"http", "https"} or len(labels) < 2
            or not any(char.isalpha() for char in labels[-1])
            or host.rstrip(".").endswith((".localhost", ".local", ".internal", ".invalid", ".test"))
            or host.rstrip(".") in {"example.org", "example.com", "example.net"}
            or parsed.username is not None or parsed.password is not None):
        raise ValueError("Expected a public website URL without credentials")
    return value


def text(value, field, size):
    if not isinstance(value, str) or not value.strip() or len(value.strip()) > size:
        raise ValueError(f"{field} requires non-empty text up to {size} characters")
    return value.strip()


def validate(payload, edition, now=None, *, today=True):
    key = EDITIONS[edition]
    if not isinstance(payload, dict) or not isinstance(payload.get(key), list) or payload.get("demo"):
        raise ValueError(f"Expected a real batch with a {key} array")
    updated = timestamp(payload.get("updatedAt"))
    now = (now or datetime.now(SHANGHAI)).astimezone(SHANGHAI)
    if today and (updated.date() != now.date() or updated > now):
        raise ValueError("updatedAt must be today in Asia/Shanghai and cannot be in the future")
    if (key == "news" and len(payload[key]) < 5) or len(payload[key]) > 200:
        raise ValueError("Expected 5 to 200 news items, or up to 200 events")
    items, seen = [], set()
    for raw in payload[key]:
        if not isinstance(raw, dict):
            raise ValueError("Items must be JSON objects")
        fields = NEWS_FIELDS if key == "news" else EVENT_FIELDS
        item = {name: text(raw.get(name), name, size) for name, size in fields.items()}
        url_key = "url" if key == "news" else "sourceUrl"
        url = public_url(raw.get(url_key))
        if url in seen:
            raise ValueError("Each item requires a distinct source URL")
        seen.add(url)
        item[url_key] = url
        if key == "news":
            tags = raw.get("tags")
            if not isinstance(tags, list) or len(tags) > 4:
                raise ValueError("tags must be a list with up to four labels")
            item["tags"] = [text(tag, "tag", 30) for tag in tags]
        else:
            start = raw.get("startAt")
            if isinstance(start, str) and re.fullmatch(r"\d{4}-\d{2}-\d{2}", start):
                date.fromisoformat(start)
            else:
                timestamp(start)
            item["startAt"] = start
            registration = raw.get("registrationUrl")
            item["registrationUrl"] = public_url(registration) if registration is not None else None
        items.append(item)
    return {"schemaVersion": 1, "demo": False, "updatedAt": updated.isoformat(), key: items}


def run_json(command, body=None):
    result = subprocess.run(command, input=json.dumps(body) if body is not None else None,
                            text=True, stdout=subprocess.PIPE, check=True, timeout=30)
    return json.loads(result.stdout)


def gh(path, body=None, *, method="PUT"):
    command = ["gh", "api", path]
    if body is not None:
        command += ["--method", method, "--input", "-"]
    return run_json(command, body)


def target_repo(value):
    if value is None:
        origin = subprocess.run(["git", "remote", "get-url", "origin"], capture_output=True,
                                text=True, check=True, timeout=10).stdout.strip()
        match = re.fullmatch(r"(?:https://github\.com/|git@github\.com:|ssh://git@github\.com/)([^/]+/[^/]+?)(?:\.git)?", origin)
        value = match[1] if match else ""
    if not re.fullmatch(r"[\w.-]+/[\w.-]+", value, flags=re.ASCII):
        raise ValueError("Supply a GitHub target as --repo OWNER/REPO")
    return value


def setup(repo):
    info = gh(f"repos/{repo}")
    if not info.get("permissions", {}).get("push"):
        raise ValueError("Current GitHub account needs write access to the repository")
    branch = info["default_branch"]
    if info.get("has_pages"):
        pages = gh(f"repos/{repo}/pages")
    else:
        pages = gh(f"repos/{repo}/pages", {"build_type": "legacy", "source": {"branch": branch, "path": "/docs"}},
                   method="POST")
    if pages.get("source") != {"branch": branch, "path": "/docs"}:
        raise ValueError("In Settings / Pages, choose Deploy from a branch and select /docs")
    return {"repository": repo, "siteUrl": pages["html_url"], "branch": branch}


def publish(repo, branch, edition, batch):
    key = EDITIONS[edition]
    path = f"repos/{repo}/contents/docs/feeds/v1/{edition}.json"
    current = run_json(["gh", "api", "--method", "GET", path, "-f", f"ref={branch}"])
    previous = json.loads(base64.b64decode(current["content"]))
    if previous.get("demo") is not True:
        if previous[key] == batch[key]:
            return {"status": "unchanged", "updatedAt": previous["updatedAt"]}
        if timestamp(previous["updatedAt"]) >= timestamp(batch["updatedAt"]):
            raise ValueError("The repository already has an equal or newer batch")
    encoded = (json.dumps(batch, ensure_ascii=False, indent=2) + "\n").encode()
    result = gh(path, {"message": f"Publish {edition} feed for {batch['updatedAt'][:10]}",
                       "branch": branch, "sha": current["sha"],
                       "content": base64.b64encode(encoded).decode()})
    return {"status": "committed", "commit": result["commit"]["sha"], "count": len(batch[key])}


def verify(site_url, edition, batch):
    parsed = urlsplit(site_url)
    if (parsed.scheme != "https" or not parsed.hostname or parsed.username
            or parsed.query or parsed.fragment):
        raise ValueError("Supply the HTTPS Pages base URL")
    cache_key = int(timestamp(batch["updatedAt"]).timestamp())
    url = f"{site_url.rstrip('/')}/feeds/v1/{edition}.json?batch={cache_key}"
    published = run_json(["curl", "--fail", "--silent", "--show-error", "--max-time", "15", "--", url])
    if published != batch:
        raise ValueError("The live feed does not yet match the batch")
    return {"status": "live", "updatedAt": batch["updatedAt"], "url": url.split("?")[0]}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest="command", required=True)
    commands.add_parser("setup").add_argument("--repo")
    for command in ("validate", "publish", "verify"):
        subparser = commands.add_parser(command)
        subparser.add_argument("edition", choices=EDITIONS)
        subparser.add_argument("batch", type=Path)
        if command == "publish":
            subparser.add_argument("--repo", required=True)
            subparser.add_argument("--branch", default="main")
        elif command == "verify":
            subparser.add_argument("--site-url", required=True)
    args = parser.parse_args()
    try:
        if args.command == "setup":
            result = setup(target_repo(args.repo))
        else:
            batch = validate(json.loads(args.batch.read_text(encoding="utf-8")), args.edition,
                             today=args.command != "verify")
            if args.command == "publish":
                result = publish(target_repo(args.repo), args.branch, args.edition, batch)
            elif args.command == "verify":
                result = verify(args.site_url, args.edition, batch)
            else:
                result = {"status": "validated", "count": len(batch[EDITIONS[args.edition]])}
    except (OSError, KeyError, ValueError, subprocess.SubprocessError) as error:
        parser.exit(1, f"{error}\n")
    print(json.dumps(result, ensure_ascii=False))


if __name__ == "__main__":
    main()
