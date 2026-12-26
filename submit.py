#!/usr/bin/env python3
"""Sends your take-home to our API. TAKEHOME.md says exactly what is sent.

    python3 submit.py --preview   list every file that would be sent. Sends nothing and needs no link
    python3 submit.py --check     send your work to the server to ask if anything is missing. Hands nothing in
    python3 submit.py             hand in the part you're on, then fetch the next one
    python3 submit.py --status    show where you are and your deadline
    python3 submit.py --get       fetch the files of the parts that are open, for example after a dropped connection
    python3 submit.py --zip       write the same files to submission.zip, to send on your page if this can't reach us

It asks for your personal link, or reads it from TAKEHOME_LINK. It never saves the link.
"""
import argparse
import getpass
import hashlib
import io
import json
import os
import re
import subprocess
import sys
import urllib.error
import urllib.request
import zipfile
from datetime import datetime
from pathlib import Path

HERE = Path(__file__).resolve().parent
LIMIT = 4 * 1024 * 1024
SEND = ("answers", "docs", "solution")       # only what is in these folders is ever sent
# Never sent, even from those folders. .gitignore has the same list, so your repo and what you submit match.
FOLDERS = {".git", "node_modules", ".venv", "venv", "__pycache__", ".pytest_cache", ".mypy_cache", ".ruff_cache", ".terraform", ".pulumi",
           ".idea", ".vscode", ".ssh", ".aws", ".azure"}
SECRETS = re.compile(r"^\.env(\..*)?$|\.(pem|key|pfx|p12|tfstate|tfstate\.backup|tfvars|tfvars\.json)$|^id_(rsa|ed25519)$|^\.(netrc|npmrc|pypirc)$", re.I)
LOOKS_SECRET = re.compile(rb"-----BEGIN (?:RSA |EC |OPENSSH )?PRIVATE KEY-----|\bAKIA[0-9A-Z]{16}\b|\bgh[pousr]_[A-Za-z0-9]{36}\b"
                          rb"|\bsk-[A-Za-z0-9_-]{32,}\b|\bxox[abp]-[A-Za-z0-9-]{20,}\b|AccountKey=[A-Za-z0-9+/=]{60,}")
# What running your work makes. In a Git repo .gitignore decides, and this is only for a folder that isn't one.
MADE = re.compile(r"(^|/)dist/|\.(db|sqlite|sqlite3|duckdb)(-wal|-shm|\.wal)?$", re.I)
FINE = {".env.example", ".env.sample", ".env.template"}


# ---------------------------------------------------------------- what is sent

def collect(root):
    """What is sent, what never is, and what Git ignores."""
    files, left_out, unseen = [], [], []
    if in_git():
        listed = raw("git", "ls-files", "-z", "--others", "--ignored", "--exclude-standard", "--directory", "--", *SEND).split("\0")
        skip = {p for p in listed if p}
        ignored = lambda rel: rel in skip
    else:
        ignored = lambda rel: bool(MADE.search(rel))
    for top in SEND:
        if (root / top).is_symlink():
            left_out.append(top + "/")
        elif ignored(top + "/"):
            unseen.append(top + "/")
        else:
            walk(root, root / top, ignored, files, left_out, unseen)
    return files, left_out, unseen


def walk(root, top, ignored, files, left_out, unseen):
    for folder, names, here in os.walk(top):
        for n in list(names):
            if n in FOLDERS or os.path.islink(os.path.join(folder, n)):
                names.remove(n)
                if n != ".git":
                    left_out.append(Path(folder, n).relative_to(root).as_posix() + "/")
            elif ignored(Path(folder, n).relative_to(root).as_posix() + "/"):
                names.remove(n)
                unseen.append(Path(folder, n).relative_to(root).as_posix() + "/")
        names.sort()
        for n in sorted(here):
            path = Path(folder, n)
            rel = path.relative_to(root).as_posix()
            if path.is_symlink() or private(n):
                left_out.append(rel)
            elif n == ".DS_Store":
                continue
            elif ignored(rel):
                unseen.append(rel)
            else:
                files.append((rel, path.read_bytes()))


def raw(*command):
    try:
        done = subprocess.run(command, cwd=HERE, capture_output=True, encoding="utf-8", errors="replace", timeout=20)
        return done.stdout if done.returncode == 0 else ""
    except (OSError, subprocess.TimeoutExpired):
        return ""


def run(*command):
    return raw(*command).strip()


def private(rel):
    """True for a path we never send: a name that often holds a secret, or a folder like node_modules."""
    *folders, name = rel.rstrip("/").split("/")
    return bool(FOLDERS & {*folders, name}) or bool(SECRETS.search(name) and name not in FINE)


def in_git():
    """True if this folder is the top of a Git repo."""
    top = run("git", "rev-parse", "--show-toplevel")
    return bool(top) and Path(top).resolve() == HERE


def uncommitted():
    """Names of changed files that we send, so nobody is told to push a secret. With -z Git writes names as they are, and a renamed file's old name follows its new one."""
    names, parts = [], iter(raw("git", "status", "--porcelain", "-z", "-uall", "--", *SEND).split("\0"))
    for part in parts:
        if part:
            names.append(part[3:])
            if "R" in part[:2] or "C" in part[:2]:
                next(parts, None)
    return [n for n in names if not private(n)][:200]


def git_facts(ask_github=True):
    """The repo's address, your username, and commit ids with their times. No messages, no emails, no tokens."""
    repo = ""
    for name in ["origin"] + run("git", "remote").split():
        # Only the owner and the name are taken, so a password or key in the address stays here.
        got = re.search(r"github\.com[/:]([\w.-]+)/([\w.-]+?)(?:\.git)?/?$", run("git", "remote", "get-url", name))
        if got:
            repo = f"https://github.com/{got[1]}/{got[2]}"
            break
    if not in_git():
        return {"repo": "", "user": "", "branch": "", "commits": [], "uncommitted": []}
    commits = [dict(zip(("id", "at"), line.split())) for line in run("git", "log", "-500", "--format=%H %cI").splitlines()]
    return {
        "repo": repo,
        "user": run("gh", "api", "user", "--jq", ".login") if ask_github else "",     # asks the GitHub tool for the name only
        "branch": run("git", "rev-parse", "--abbrev-ref", "HEAD"),
        "commits": commits,
        "uncommitted": uncommitted(),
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
                text = f"the server answered {e.code}. Run --status to see where you are."
            sys.exit("Not accepted: " + text)
        except OSError as e:
            sys.exit(f"We couldn't reach the server ({getattr(e, 'reason', e)}). Run --status to see where you are, then try again. TAKEHOME.md has the steps.")


def fetch(server):
    """Writes the files of every open part. A file that is already here is never changed."""
    new, kept = [], []
    with zipfile.ZipFile(io.BytesIO(server.call("GET", "kit"))) as z:
        for e in z.infolist():
            path = (HERE / e.filename).resolve()
            if HERE not in path.parents:
                sys.exit("The server sent a path outside this folder. Nothing more was written.")
            if path.exists():
                same = path.read_bytes().replace(b"\r\n", b"\n") == z.read(e).replace(b"\r\n", b"\n")       # Git may change line endings
                kept += [e.filename] if not same and e.filename.startswith(("brief/", "starter/")) else []
                continue
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_bytes(z.read(e))
            new.append(e.filename)
    show = [n for n in new if n.startswith(("brief/", "answers/"))]
    print(f"{len(new)} new files" + (": " + ", ".join(show) + (" and more" if len(show) < len(new) else "") if show else "") if new else "There are no new files.")
    for n in kept[:20]:
        print("Yours differs from ours, so we left it alone:", n)
    if kept:
        print(f"{len(kept)} of your files differ from ours. To get ours, move yours out of the way and run --get again.")


def tell(state):
    if state["over"]:
        return print("You've finished. Thank you." if state["over"] == "complete" else "The deadline has passed.")
    now = next((s["title"] for s in state["steps"] if s["state"] == "now"), "Press Start on your page")
    print(f"Now: {now}." + (f" Deadline: {state['deadline_text']}." if state.get("deadline_text") else ""))
    if state.get("reader"):
        print(f"Before the last part, add the GitHub user {state['reader']} as a collaborator on your repo, or leave it if you'd rather not. See TAKEHOME.md.")
    if state.get("questions"):
        print("Your page has a few questions for you, with a clock. Open it when you have 15 quiet minutes.")
    elif state.get("checking"):
        print("We're still looking at your last submission. Run --status in a minute.")
    for reason in state.get("sent_back") or []:
        print("Sent back:", reason)


def main():
    ask = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    one = ask.add_mutually_exclusive_group()
    for name in ("preview", "check", "status", "get", "zip"):
        one.add_argument("--" + name, action="store_true")
    ask.add_argument("--send-anyway", action="store_true", help="send files that look like they hold a password or a key")
    opts = ask.parse_args()
    if opts.status or opts.get:
        server = Server()
        if opts.get:
            fetch(server)
        return tell(server.call("GET", "state"))

    archive = HERE / "submission.zip"
    if opts.zip:
        archive.unlink(missing_ok=True)     # so an older one can't be sent by mistake if this stops halfway
    files, left_out, unseen = collect(HERE)
    offline = opts.preview or opts.zip
    git = git_facts(ask_github=not offline)
    if opts.preview:
        for rel, body in files:
            print(f"{len(body):>10,}  {rel}")
    if left_out:
        print("Left out:", ", ".join(left_out[:12]) + (f" and {len(left_out) - 12} more" if len(left_out) > 12 else ""))
    if unseen:
        print("Also left out, because Git ignores them:" if in_git() else "Also left out, because running your work makes them:", ", ".join(unseen[:40]) + (f" and {len(unseen) - 40} more" if len(unseen) > 40 else ""))
        print("If one of them belongs to your answer, " + ("add it with git add -f." if in_git() else "make this folder a Git repo and add it with git add -f."))
    risky = [rel for rel, body in files if LOOKS_SECRET.search(body)]
    for rel in risky:
        print("This may hold a password or a key:", rel)
    if risky and not opts.preview and not opts.send_anyway:
        sys.exit("Nothing was sent. Take it out, or if it's invented run the same command with --send-anyway.")
    print("GitHub repo:", git["repo"] or "none found. You need one before the end, see TAKEHOME.md.")
    if offline:
        print(f"Branch {git['branch'] or 'unknown'}, and the ids and times of {len(git['commits'])} commits")
        print("GitHub user: looked up only when you submit with the command")
    else:
        print("GitHub user:", git["user"] or "not known, the GitHub command line tool isn't signed in. That's fine.")
    if git["uncommitted"]:
        print("Not committed yet:", ", ".join(git["uncommitted"][:12]) + (" and more" if len(git["uncommitted"]) > 12 else "") + ". Commit and push, so your repo matches what you submit.")
    data, sizes = pack([(".takehome/git.json", json.dumps(git).encode())] + files)
    print(f"{len(files)} files, {len(data) / 1048576:.2f} MB")
    if len(data) > LIMIT:
        print(f"That's over the limit of {LIMIT >> 20} MB, so nothing was sent{' and there is no submission.zip' if opts.zip else ''}. The largest files are:")
        sys.exit("\n".join(f"  {size / 1048576:.1f} MB  {rel}" for size, rel in sizes[:5]))
    if opts.preview:
        return print("This was a preview. Nothing was sent.")
    if opts.zip:
        archive.write_bytes(data)
        return print(f"Wrote submission.zip at {datetime.now():%H:%M}, fingerprint {hashlib.sha256(data).hexdigest()[:16]}. Nothing was sent. Send it on your page.")

    server = Server()
    got = server.call("POST", "submit" + ("?check=1" if opts.check else ""), data)
    report = got["report"]
    for path in sorted(set(report["secrets"]) - set(risky)):
        print("This may hold a password or a key:", path)
    for p in got["problems"]:
        print("Missing:", p["text"])
    for text in got["notes"]:
        print("Note:", text)
    if opts.check:
        print("Nothing was handed in, and the server didn't keep the files." + ("" if got["problems"] else " This part looks complete."))
        sys.exit(1 if got["problems"] else 0)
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
