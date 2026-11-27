#!/usr/bin/env python3
"""Watch a Hey abby box and print every datapoint that changes. READ ONLY.
Change one thing at a time in the app (or on the box) and see which DP moves.

  ABBY_ID=... ABBY_KEY=... ABBY_IP=... python3 dp_watch.py [seconds, default 1200]
"""
import os, sys, time, tinytuya

dur = int(sys.argv[1]) if len(sys.argv) > 1 else 1200
d = tinytuya.Device(os.environ["ABBY_ID"], os.environ["ABBY_IP"], os.environ["ABBY_KEY"], version=3.4)
d.set_socketTimeout(6)

def snap():
    s = d.status()
    return s.get("dps", {}) if isinstance(s, dict) else {}

start = time.time()
prev = snap()
print(f"[t=0.0] baseline: {prev}", flush=True)
while time.time() - start < dur:
    time.sleep(1.5)
    try:
        cur = snap()
    except Exception:
        continue
    if not cur:          # the box sometimes returns an empty read right after a write; ignore it
        continue
    for k, v in cur.items():
        if prev.get(k, "<new>") != v:
            print(f"[t={time.time() - start:.1f}] DP {k}: {prev.get(k, '<new>')!r} -> {v!r}", flush=True)
    prev = cur
