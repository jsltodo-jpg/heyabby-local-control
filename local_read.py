#!/usr/bin/env python3
"""Read a Hey abby grow box over your LAN (Tuya local protocol 3.4). READ ONLY.

  pip install tinytuya
  ABBY_ID=<device id> ABBY_KEY=<local key> ABBY_IP=<box ip> python3 local_read.py

Prints status() and a full datapoint scan. Nothing is written to the box.
"""
import json, os, tinytuya

dev, key, ip = os.environ["ABBY_ID"], os.environ["ABBY_KEY"], os.environ["ABBY_IP"]
d = tinytuya.Device(dev, ip, key, version=3.4)
d.set_socketTimeout(8)
print("== status() ==")
print(json.dumps(d.status(), indent=2))
print("\n== full local datapoint scan ==")
dps = d.detect_available_dps()
print(json.dumps(dps, indent=2))
print(f"\n{len(dps)} datapoints visible locally")
