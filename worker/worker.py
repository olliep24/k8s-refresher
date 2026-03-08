import os
import time
import json
import redis

REDIS_HOST = os.environ.get("REDIS_HOST", "redis")
REDIS_PORT = int(os.environ.get("REDIS_PORT", 6379))
CHUNK_KEY = os.environ["CHUNK_KEY"]  # e.g. "chunk:0"


def main():
    r = redis.Redis(host=REDIS_HOST, port=REDIS_PORT, decode_responses=True)

    raw = r.get(CHUNK_KEY)
    if raw is None:
        print(f"[worker] No data found for key {CHUNK_KEY!r}, exiting.")
        return

    rows = json.loads(raw)
    print(f"[worker] Processing {CHUNK_KEY!r} — {len(rows)} rows")
    for row in rows:
        print(f"  sort={row['sort']!r}  effort={row['effort']!r}")

    sleep_secs = len(rows)
    print(f"[worker] Simulating work for {sleep_secs}s ...")
    time.sleep(sleep_secs)

    r.set(f"{CHUNK_KEY}:status", "done")
    print(f"[worker] Done. Marked {CHUNK_KEY!r} as complete.")


if __name__ == "__main__":
    main()
