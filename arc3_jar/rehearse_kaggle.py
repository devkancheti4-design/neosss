"""Rehearse the Kaggle competition rerun locally, end to end, with the notebook's own code.

  - a local gateway: arc_agi's server in COMPETITION MODE (one make per game, level resets only, one scorecard),
    OFFLINE over the cached public games in environment_files/, on localhost:8001;
  - the notebook's run script (scripts/build_jar_notebook.RUN), with KAGGLE_IS_COMPETITION_RERUN=1 and only the
    paths swapped: /kaggle/input/... -> a temp copy of the framework, /kaggle/working -> a temp dir,
    gateway -> localhost.
Prints the framework's log tail and the closed scorecard.   .venv/bin/python scripts/rehearse_kaggle.py [games]"""
import os
import shutil
import subprocess
import sys
import tempfile
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
import build_jar_notebook as b  # noqa: E402

games = sys.argv[1] if len(sys.argv) > 1 else ""
tmp = Path(tempfile.mkdtemp(prefix="jar_rehearsal_"))
comp, work = tmp / "input", tmp / "working"
(comp / "arc_agi_3_wheels").mkdir(parents=True)
work.mkdir()
shutil.copytree(ROOT / "vendor" / "ARC-AGI-3-Agents", comp / "ARC-AGI-3-Agents", ignore=shutil.ignore_patterns(".git"))
run = (b.RUN.replace(b.COMP, str(comp)).replace("/kaggle/working", str(work))
       .replace("http://gateway:8001", "http://localhost:8001").replace("HOST=gateway", "HOST=localhost"))
if games:                                     # play only these games (main.py --game takes a comma list of prefixes)
    run = run.replace("python main.py --agent myagent", f"python main.py --agent myagent --game {games}")

server = subprocess.Popen(
    [sys.executable, "-c", "import logging; logging.disable(logging.CRITICAL); import arc_agi; from arc_agi import "
     "OperationMode; arc_agi.Arcade(operation_mode=OperationMode.OFFLINE).listen_and_serve(port=8001, "
     "competition_mode=True)"], cwd=ROOT, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
try:
    time.sleep(3)
    env = dict(os.environ, KAGGLE_IS_COMPETITION_RERUN="1", PATH=f"{Path(sys.executable).parent}:{os.environ['PATH']}")
    t0 = time.time()
    p = subprocess.run([sys.executable, "-c", run], env=env, capture_output=True, text=True)
    log = p.stdout + p.stderr
    (ROOT.parent / "results").mkdir(exist_ok=True)
    (ROOT.parent / "results" / "rehearsal.log").write_text(log)
    keep = [ln for ln in log.splitlines() if any(k in ln for k in ("Traceback", "Error", "error", "score", "levels_completed",
                                                                    "Finishing", "Exiting", "$ "))]
    print("\n".join(keep[-60:]))
    print(f"\nrehearsal finished in {time.time() - t0:.0f} s, exit {p.returncode}; full log: arc3/results/rehearsal.log")
finally:
    server.terminate()
