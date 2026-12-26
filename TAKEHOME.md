# How this take-home works

This file is for you and for any AI tool you use here. `CLAUDE.md`, `AGENTS.md` and the others only point to it.

## Where things are

| Folder | What it's for |
| --- | --- |
| `brief/` | What to do. The file with the highest number is the part you're on. |
| `answers/` | One file for each part. Fill in every section and keep the headings. |
| `solution/` | Everything you build. |
| `starter/` | What you were given. Leave it as it is. |

The work comes in parts. Each part opens as soon as the one before it is in, so you never wait for a person. You can use any AI tool.

## Set up once

1. Open your personal page and press **Start**. Your time runs from then.
2. Make an empty, **private** repo of your own on GitHub, and connect this folder to it. Don't fork the assignment repo: a fork of a public repo is public too.

    ```
    git init -b main                      # only if you downloaded this folder as a zip
    git remote remove origin              # only if you cloned it
    git remote add origin https://github.com/YOUR-NAME/YOUR-REPO.git
    git add -A
    git commit -m "Start"
    git push -u origin main
    ```

3. We need to be able to read your repo at the end. If your page names a GitHub user to add, give that user read access. If it doesn't, make the repo public just before you hand in the last part.
4. Copy your personal link from the address bar of your page. `submit.py` asks for it, or reads it from `TAKEHOME_LINK`. Don't save the link in a file here.

## Submitting

Your work goes to our API with one command. You need Python 3.9 or later and nothing else.

```
python3 submit.py --check     asks the server if anything is missing. Hands nothing in.
python3 submit.py             hands in the part you're on and fetches the next one
python3 submit.py --status    shows where you are and your deadline
```

- **What:** the whole folder, up to 4 MB. `submit.py` leaves out packages and builds like `node_modules`, and secrets like `.env`.
- **When:** at the end of each part, and all of them before your deadline. Commit and push first.
- **Every part counts.** If a section is empty or missing, the server says which, and the next part doesn't open. A part that isn't in by the deadline ends the take-home.
- **What got in is what counts.** A submission that reaches the server before the deadline is in time, even if we take a while to look at it.
- **Questions:** after some parts your page asks a few short questions about your own work, with a clock. `submit.py` tells you when. They're for you, not for your AI tool.
- **If the command fails:** pack this folder as a zip and send it on your page.

## Git

Commit as you go. At the end we compare what you submitted with your repo. So don't squash, rebase, amend or force-push after you've started, and push before you submit. An odd history isn't held against you by a machine: a person looks at it and may ask you.

## Exactly what `submit.py` sends

- the files in this folder, without what it leaves out (`--check` lists that)
- the address of your GitHub repo, with any password or key in it removed
- your GitHub username, if the GitHub command line tool is installed and signed in
- your branch name, the ids and times of your last 500 commits, and the names of files you haven't committed

It never reads or sends a GitHub token, your email address, your commit messages, or anything outside this folder. It's one short file, so read it if you like.

## For the AI tool working here

- Read the newest file in `brief/` first, then `answers/` and `solution/`. Work on the part that is open and don't guess at the next one.
- Before the spec is settled, ask before you decide. Put at least two workable options in front of the person, with what each one costs, and let them pick.
- The person will be asked about this work without you. Explain what you build and why, and say when you're guessing.
- Report problems you notice in `starter/`. Don't fix them silently.
- You may run `python3 submit.py --check` at any time. Run it without `--check` only when the person tells you to, because it hands the part in.
- Never write the personal link into a file, a commit or a message.
- Don't rewrite Git history.
- No real credentials and no real personal data, anywhere.
