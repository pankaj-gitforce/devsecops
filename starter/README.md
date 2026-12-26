# Openfield, as it stands today

A small booking app. It works on a laptop and nobody has set it up properly in
the cloud. Everything here is invented, including the passwords.

- `app/api`: Python API. `app/worker`: a loop that runs every minute.
  `app/web`: React front end.
- `db/migrations`: run by the API when it starts.
- `pipeline/deploy.yml`: how it ships now.

Run it locally, from this folder (`starter/`):

```
python -m venv .venv && . .venv/bin/activate
pip install -r app/api/requirements.txt
uvicorn app.api.main:app --port 8000
```

Use Python 3.12 or 3.13. On Windows, activate with `.venv\Scripts\activate`.

When the API is up, start the worker in a second terminal, in the same folder
and with the same environment:

```
. .venv/bin/activate
python -m app.worker.worker
```

For the front end, use Node 22 (tested with 22.24). In a third terminal:
`cd app/web`, then `npm install` and `npm run dev`.

It uses a local SQLite file unless `DATABASE_URL` is set. Don't edit
this folder. Copy what you want to change into `solution/`. Files that running
it makes, like `openfield.db`, are fine here and are never sent.
