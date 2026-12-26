#!/usr/bin/env python3
"""Sends your take-home to our API. TAKEHOME.md says exactly what is sent.

    python3 submit.py --check     ask the server if anything is missing, and hand nothing in
    python3 submit.py             hand in the part you're on, then fetch the next one
    python3 submit.py --get       fetch the files of the parts that are open
    python3 submit.py --status    show where you are and your deadline

It asks for your personal link, or reads it from TAKEHOME_LINK. It never saves the link.
"""
import argparse
import getpass
import io
import json
import os
import re
import subprocess
import sys
import urllib.error
import urllib.request
import zipfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
LIMIT = 4 * 1024 * 1024
FOLDERS = {".git", "node_modules", ".venv", "venv", "env", "__pycache__", ".pytest_cache", ".mypy_cache", ".ruff_cache", ".terraform", ".pulumi",
           ".idea", ".vscode", ".ssh", ".aws", ".azure"}
SECRETS = re.compile(r"^\.env(\..*)?$|\.(pem|key|pfx|p12|tfstate|tfstate\.backup)$|^id_(rsa|ed25519)$|^\.(netrc|npmrc|pypirc)$", re.I)
FINE = {".env.example", ".env.sample", ".env.template"}


# ---------------------------------------------------------------- what is sent

def collect(root):
    files, left_out = [], []
    for folder, names, here in os.walk(root):
        for n in list(names):
            if n in FOLDERS or os.path.islink(os.path.join(folder, n)):
                names.remove(n)
                if n != ".git":
                    left_out.append(Path(folder, n).relative_to(root).as_posix() + "/")
        names.sort()
        for n in sorted(here):
            path = Path(folder, n)
            rel = path.relative_to(root).as_posix()
            if path.is_symlink() or (SECRETS.search(n) and n not in FINE):
                left_out.append(rel)
            elif n != ".DS_Store":
                files.append((rel, path.read_bytes()))
    return files, left_out


def run(*command):
    try:
        done = subprocess.run(command, cwd=HERE, capture_output=True, text=True, timeout=20)
        return done.stdout.strip() if done.returncode == 0 else ""
    except (OSError, subprocess.TimeoutExpired):
        return ""


def git_facts():
    """The repo's address, your username, and commit ids with their times. No messages, no emails, no tokens."""
    repo = ""
    for name in ["origin"] + run("git", "remote").split():
        # Only the owner and the name are taken, so a password or key in the address stays here.
        got = re.search(r"github\.com[/:]([\w.-]+)/([\w.-]+?)(?:\.git)?/?$", run("git", "remote", "get-url", name))
        if got:
            repo = f"https://github.com/{got[1]}/{got[2]}"
            break
    top = run("git", "rev-parse", "--show-toplevel")
    if not top or Path(top).resolve() != HERE:
        return {"repo": "", "user": "", "branch": "", "commits": [], "uncommitted": []}
    commits = [dict(zip(("id", "at"), line.split())) for line in run("git", "log", "-500", "--format=%H %cI").splitlines()]
    return {
        "repo": repo,
        "user": run("gh", "api", "user", "--jq", ".login"),     # asks the GitHub tool for the name only
        "branch": run("git", "rev-parse", "--abbrev-ref", "HEAD"),
        "commits": commits,
        "uncommitted": [line[3:] for line in run("git", "status", "--porcelain", "-uall").splitlines()][:200],
    }


def pack(files):
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w", zipfile.ZIP_DEFLATED) as z:
        for rel, body in files:
            info = zipfile.ZipInfo(rel, (2026, 1, 1, 0, 0, 0))
            info.compress_type, info.external_attr = zipfile.ZIP_DEFLATED, 0o100644 << 16
            z.writestr(info, body)
        sizes = sorted(((e.compress_size, e.filename) for e in z.infolist()), reverse=True)
    return buf.getvalue(), sizes


# ---------------------------------------------------------------- talking to the server

class Server:
    def __init__(self):
        link = os.environ.get("TAKEHOME_LINK") or getpass.getpass("Your personal link (it won't show while you paste): ")
        got = re.fullmatch(r"(https://[^/\s#]+|http://(?:localhost|127\.0\.0\.1)(?::\d+)?)/?#/c/([\w-]{40,})", link.strip())
        if not got:
            sys.exit("That doesn't look like your personal link. Copy the whole address of your page.")
        self.url, self.token = got.groups()

    def call(self, method, path, body=None):
        req = urllib.request.Request(self.url + "/api/c/" + path, data=body, method=method, headers={
            "Authorization": "Bearer " + self.token, "X-Takehome": "1", "Content-Type": "application/zip", "User-Agent": "takehome-submit"})
        try:
            with urllib.request.urlopen(req, timeout=150) as r:
                data = r.read()
                return data if r.headers.get_content_type() == "application/zip" else json.loads(data)
        except urllib.error.HTTPError as e:
            try:
                text = json.load(e)["error"]
            except (ValueError, KeyError):
                text = f"the server answered {e.code}. Try again, or send a zip on your page."
            sys.exit("Not accepted: " + text)
        except OSError as e:
            sys.exit(f"We couldn't reach the server ({getattr(e, 'reason', e)}). Try again, or send a zip on your page.")


def fetch(server):
    """Writes the files of every open part. A file that is already here is never changed."""
    new, kept = [], []
    with zipfile.ZipFile(io.BytesIO(server.call("GET", "kit"))) as z:
        for e in z.infolist():
            path = (HERE / e.filename).resolve()
            if HERE not in path.parents:
                sys.exit("The server sent a path outside this folder. Nothing more was written.")
            if path.exists():
                kept += [e.filename] if path.read_bytes() != z.read(e) and e.filename.startswith("brief/") else []
                continue
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_bytes(z.read(e))
            new.append(e.filename)
    show = [n for n in new if n.startswith(("brief/", "answers/"))]
    print(f"{len(new)} new files" + (": " + ", ".join(show) + (" and more" if len(show) < len(new) else "") if show else "") if new else "You have every file that is open.")
    for n in kept:
        print("Yours differs from ours, so we left it alone:", n)


def tell(state):
    if state["over"]:
        return print("You've finished. Thank you." if state["over"] == "complete" else "The deadline has passed.")
    now = next((s["title"] for s in state["steps"] if s["state"] == "now"), "Press Start on your page")
    print(f"Now: {now}." + (f" Deadline: {state['deadline_text']}." if state.get("deadline_text") else ""))
    if state.get("reader"):
        print(f"Give the GitHub user {state['reader']} read access to your repo, so we can compare it with what you submitted.")
    if state.get("questions"):
        print("Your page has a few questions for you, with a clock. Open it when you have 15 quiet minutes.")
    elif state.get("checking"):
        print("We're still looking at your last submission. Run --status in a minute.")
    for reason in state.get("sent_back") or []:
        print("Sent back:", reason)


def main():
    ask = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    for name in ("check", "get", "status"):
        ask.add_argument("--" + name, action="store_true")
    opts = ask.parse_args()
    if opts.status or opts.get:
        server = Server()
        if opts.get:
            fetch(server)
        return tell(server.call("GET", "state"))

    files, left_out = collect(HERE)
    git = git_facts()
    if left_out:
        print("Left out:", ", ".join(left_out[:12]) + (f" and {len(left_out) - 12} more" if len(left_out) > 12 else ""))
    print("GitHub repo:", git["repo"] or "none found. You need one before the end, see TAKEHOME.md.")
    print("GitHub user:", git["user"] or "not known, the GitHub command line tool isn't signed in. That's fine.")
    if git["uncommitted"]:
        print(f"{len(git['uncommitted'])} files aren't committed yet. Commit and push them, so your repo matches what you submit.")
    data, sizes = pack([(".takehome/git.json", json.dumps(git).encode())] + files)
    print(f"{len(files)} files, {len(data) / 1048576:.2f} MB")
    if len(data) > LIMIT:
        print(f"That's over the limit of {LIMIT >> 20} MB, so nothing was sent. The largest files are:")
        sys.exit("\n".join(f"  {size / 1048576:.1f} MB  {rel}" for size, rel in sizes[:5]))

    server = Server()
    got = server.call("POST", "submit" + ("?check=1" if opts.check else ""), data)
    report = got["report"]
    for text in report["missing"]:
        print("Not found:", text)
    for path in report["secrets"]:
        print("This may hold a password or a key:", path)
    for p in got["problems"]:
        print("Missing:", p["text"])
    if opts.check:
        return print("Nothing was handed in." + ("" if got["problems"] else " This part looks complete."))
    print(f"The server received it at {got['received']}. Fingerprint {got['sha256'][:16]}.")
    if got["problems"]:
        sys.exit("This part is not in yet. Fix what's missing and submit again.")
    print("This part is in.")
    state = got["state"]
    for _ in range(4):                      # the server may need a moment to look at it
        if not state.get("checking"):
            break
        state = server.call("POST", "wait")
    fetch(server)
    tell(state)


if __name__ == "__main__":
    main()
