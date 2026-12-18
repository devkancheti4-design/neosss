"""Totals of the big build.  OUT=/data/out python3 gpu/summary.py"""
import json, os
R = [json.loads(l) for l in open(os.environ.get("OUT", "out") + "/chunks.jsonl")]
bits = {}
for r in R:
    for k, v in r["bits"].items():
        bits[k] = bits.get(k, 0) + v
B = sum(r["bytes"] for r in R); T = sum(bits.values())
print(f"{sum(r['pages'] for r in R)} pages, {B/1e6:.1f} MB -> {T/8/1e6:.2f} MB ({T/B:.4f} bits per byte), model {R[0]['model']}")
for k, v in sorted(bits.items(), key=lambda x: -x[1]):
    print(f"  {k:16s} {v/8/1e6:9.2f} MB  {100*v/T:5.1f}%")
print("Add the fused file's relations + titles + index (~7.3 MB) for the whole file.")
