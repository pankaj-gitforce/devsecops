"""Every minute: let go of unpaid holds and delete student ID photos after 30 days."""
import os
import time
from datetime import datetime, timezone
from pathlib import Path

from sqlalchemy import create_engine, text

engine = create_engine(os.getenv("DATABASE_URL", "sqlite:///./openfield.db"))
UPLOAD_DIR = Path(os.getenv("UPLOAD_DIR", "./uploads"))


def run_once():
    now = datetime.now(timezone.utc)
    with engine.begin() as db:
        freed = db.execute(text("update bookings set status='expired' where status='held' and hold_until < :n"),
                           {"n": now.isoformat()}).rowcount
    gone = 0
    for f in UPLOAD_DIR.glob("*"):
        if now.timestamp() - f.stat().st_mtime > 30 * 86400:
            f.unlink()
            gone += 1
    return freed, gone


if __name__ == "__main__":
    while True:
        print("freed %d holds, deleted %d photos" % run_once(), flush=True)
        time.sleep(60)
