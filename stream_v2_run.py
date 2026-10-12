"""Y4 of THE COMBINATION LAW v2: the 12-skill mixed stream with all laws (allaws_test arm A), the small jars being
combination-law-v2 twins (ENGINE rel2), fresh seed 120.   python3 stream_v2_run.py [seed]"""
import json, sys
import os
import allaws_test as aw

seed = int(sys.argv[1]) if len(sys.argv) > 1 else 120
ENGINE = os.environ.get("STREAM_ENGINE", "rel2")
r = aw.run(seed, ENGINE, True)
r["arm"] = f"A all laws, {ENGINE} + twins"
json.dump(r, open(f"stream_{ENGINE}_results_s{seed}.json" if ENGINE != "rel2" else f"stream_v2_results_s{seed}.json", "w"), indent=1)
real = [f for f in r["final"] if not f["skill"].startswith("noise")]
print(f"seed {seed} all laws ({ENGINE} twins): skills >= 90%: {sum(f['right'] >= 0.9 for f in real)} of 11 | "
      + " ".join(f"{f['skill']}:{round(100 * f['right'])}" for f in r["final"])
      + f" | wrong max {100 * max(f['wrong'] for f in r['final']):.1f}% retired {r['retired']} bit-for-bit {r['archive_bit_for_bit']} {r['seconds']:.0f}s", flush=True)
