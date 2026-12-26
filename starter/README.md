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
pip install fastapi uvicorn python-multipart SQLAlchemy
uvicorn app.api.main:app --port 8000
```

On Windows, activate with `.venv\Scripts\activate`. For the front end, in a
second terminal: `cd app/web`, then `npm install` and `npm run dev`.

It uses a local SQLite file unless `DATABASE_URL` is set. Keep this folder as it
is. Copy what you want to change into `solution/`.
