# Part 1: the spec

Openfield is a small app for booking sports pitches. It works on a laptop. Your job is to decide how it should run on Azure, build the core of that in code, and show us it is safe to run.

Openfield is invented, and so is everything in the files. There is no single right answer. We care which way you go and whether you can defend it.

## What you're given

The starter files have the app: a Python API, a small Python worker, a React front end, the database changes and today's release pipeline. **The starter has problems.** An AI tool will find most of them in minutes, so finding them earns little. What you decide to do about them is what counts.

## What Openfield needs

- **Load:** about 50 bookings an hour. Every Monday at 7 AM the new week opens and around 4,000 people arrive within two minutes. Two people must never get the same slot.
- **Personal data:** students upload a photo of an ID card for a discount. It must stay in India, be deleted after 30 days, and never appear in logs.
- **Recovery:** after a serious failure, lose at most 15 minutes of data and be back within an hour.
- **Releases:** no downtime, and back to the previous version within 10 minutes if one goes wrong, including when it changed the database.
- **People:** four developers who have never run Kubernetes. They need to see logs in production but shouldn't be able to change anything there by hand. An outside auditor needs to look around for 30 days.
- **Budget:** 500 US dollars a month for production and 120 for everything else. **You can't afford everything a security checklist would ask for.** Choose, and say what you gave up.

## What to do now

Write the spec in `answers/spec.md`. Compare at least two ways to run this on Azure, choose one, and give rough monthly prices. If you don't choose Kubernetes, say what would make you move to it. If you do, say how this team will cope.

You don't need a diagram yet. If you draw one, put it in `docs/` with your build.
