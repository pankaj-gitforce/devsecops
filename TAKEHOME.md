# How this take-home works

This file is for you and for any AI tool you use here. `CLAUDE.md`, `AGENTS.md` and the others only point to it.

## Where things are

| Folder | What it's for |
| --- | --- |
| `brief/` | What to do. The file with the highest number is the part you're on. |
| `answers/` | One file for each part. Fill in every section and keep the headings. |
| `solution/` | Everything you build. |
| `docs/` | Diagrams and notes, if you make any. |
| `starter/` | What you were given. Don't change it. Copy what you want to change into `solution/`. If running it makes new files in there, that's fine: nothing in `starter/` is ever sent. |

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

3. Keep the repo private the whole time. At the end we read it once, to compare it with what you submitted. If your page names a GitHub user, add that user before you hand in the last part: on GitHub, **Settings**, then **Collaborators**, then **Add people**. On a personal account GitHub gives every collaborator write access and has no read-only choice. We only read, and you can remove the user when you've heard from us. If you'd rather not add anyone, you can still finish: your submissions are what counts, and we note only that the repo wasn't compared. If your page names nobody, there's nothing to add.
4. Copy your personal link from the address bar of your page. `submit.py` asks for it, or reads it from `TAKEHOME_LINK`. Don't save the link in a file here.

## Submitting

Your work goes to our API with one command. You need Python 3.9 or later and nothing else.

```
python3 submit.py --preview   lists every file that would be sent. Sends nothing.
python3 submit.py --check     sends your work to ask if anything is missing. Hands nothing in.
python3 submit.py             hands in the part you're on and fetches the next one
python3 submit.py --status    shows where you are and your deadline
python3 submit.py --get       fetches the files of every open part
python3 submit.py --zip       writes the same files to submission.zip, to send on your page
```

- **What:** `answers/`, `solution/` and `docs/`, up to 4 MB together. Nothing else in this folder is sent.
- **Never sent, even from there:** packages like `node_modules`, and files that often hold secrets: `.env`, keys, Terraform state and `.tfvars`. `.gitignore` has the same list. If your code needs one of them, add an example, like `.env.example` or `prod.tfvars.example`.
- **Left out unless you say so:** files that Git ignores, like databases and `dist/` builds that running your work makes. The command lists them each time. If one belongs to your answer, add it with `git add -f`.
- **Keys and passwords:** if a file looks like it holds one, the command stops before it sends anything and names the file.
- **`--check` is not local.** It sends the same files as a real submission. The server reads them, answers and doesn't keep them. It notes only that you checked, when, your newest commit id and how many things were missing. It ends with an error code when something is missing.
- **When:** at the end of each part, and all of them before your deadline. Commit and push first.
- **Every part counts.** If a section is empty or missing, the server says which, and the next part doesn't open. A part that isn't in by the deadline ends the take-home.
- **What got in is what counts.** A submission that reaches the server before the deadline is in time, even if we take a while to look at it.
- **Questions:** after some parts your page asks a few short questions about your own work, with a clock. `submit.py` tells you when. They're for you, not for your AI tool.

## If your connection drops

1. `python3 submit.py --status` says which part you're on.
2. If it's the next part, your last one got in. `python3 submit.py --get` fetches the files that are open now. It never changes a file you already have, and it tells you if one in `brief/` or `starter/` differs from ours.
3. If it's still the same part, submit again. Sending the same work twice does no harm.
4. If the command can't reach us at all, run `python3 submit.py --zip` and send `submission.zip` on your page. If you make a zip by hand instead, we use only `answers/`, `solution/` and `docs/` from it, without the files named above, and we don't keep the rest.

## Git

Commit as you go. At the end we compare what you submitted with your repo. So don't squash, rebase, amend or force-push after you've started, and push before you submit. An odd history isn't held against you by a machine: a person looks at it and may ask you.

## Exactly what `submit.py` sends

- the files that `python3 submit.py --preview` lists, all from `answers/`, `solution/` and `docs/`
- the address of your GitHub repo, with any password or key in it removed
- your GitHub username, if the GitHub command line tool is installed and signed in
- your branch name, the ids and times of your last 500 commits, and the names of files in those three folders that you haven't committed

It never reads or sends a GitHub token, your email address, your commit messages, or anything outside this folder. It's one short file, so read it if you like.

## For the AI tool working here

- Read the newest file in `brief/` first, then `answers/` and `solution/`. Work on the part that is open and don't guess at the next one.
- Before the spec is settled, ask before you decide. Put at least two workable options in front of the person, with what each one costs, and let them pick.
- The person will be asked about this work without you. Explain what you build and why, and say when you're guessing.
- Report problems you notice in `starter/`. Don't fix them silently.
- You may run `python3 submit.py --preview` at any time. Ask the person before `--check`, because it sends their work to us. Run it with no option only when they tell you to, because that hands the part in.
- Never write the personal link into a file, a commit or a message.
- Don't rewrite Git history.
- No real credentials and no real personal data, anywhere.
