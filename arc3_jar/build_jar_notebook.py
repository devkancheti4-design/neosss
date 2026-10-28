"""Package agent/my_agent.py (THE JAR AGENT) for Kaggle, two ways:
  notebooks/jar_submission.ipynb   readable notebook (same cells as scripts/build_notebook.py, CPU, internet off)
  notebooks/jar_oneliner.txt       ONE line of Python that does everything; paste it as the only cell of a Kaggle
                                   notebook made from the competition page (no editor auto-indent can break it)
Both: in the competition rerun, install arc-agi from the competition's wheels, wait for the gateway, register
MyAgent in the framework and play every game; otherwise (Save & Run All) write the dummy submission.parquet."""
import base64
import json
import zlib
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
AGENT = (ROOT / "agent" / "my_agent.py").read_text()
COMP = "/kaggle/input/competitions/arc-prize-2026-arc-agi-3"

INIT_PY = """from typing import Type
from dotenv import load_dotenv
from .agent import Agent, Playback
from .swarm import Swarm
from .templates.random_agent import Random
from .templates.my_agent import MyAgent
load_dotenv()
AVAILABLE_AGENTS: dict[str, Type[Agent]] = {
    'random': Random,
    'myagent': MyAgent,
}
"""
ENV = """SCHEME=http
HOST=gateway
PORT=8001
ARC_API_KEY=test-key-123
ARC_BASE_URL=http://gateway:8001/
OPERATION_MODE=online
ENVIRONMENTS_DIR=
RECORDINGS_DIR=/kaggle/working/server_recording
"""

RUN = f'''import os, subprocess, sys
def sh(cmd):
    print("$", cmd, flush=True)
    subprocess.run(cmd, shell=True, check=False)
open("/tmp/my_agent.py", "w").write({AGENT!r})
sh("pip install --no-index --find-links {COMP}/arc_agi_3_wheels arc-agi python-dotenv")
if os.getenv("KAGGLE_IS_COMPETITION_RERUN"):
    sh("curl --fail --retry 999 --retry-all-errors --retry-delay 5 --retry-max-time 600 http://gateway:8001/api/games")
    sh("cp -r {COMP}/ARC-AGI-3-Agents /kaggle/working/ARC-AGI-3-Agents")
    sh("cp /tmp/my_agent.py /kaggle/working/ARC-AGI-3-Agents/agents/templates/my_agent.py")
    open("/kaggle/working/ARC-AGI-3-Agents/agents/__init__.py", "w").write({INIT_PY!r})
    open("/kaggle/working/ARC-AGI-3-Agents/.env", "w").write({ENV!r})
    sh("cd /kaggle/working/ARC-AGI-3-Agents && MPLBACKEND=agg python main.py --agent myagent")
else:
    import pandas as pd
    pd.DataFrame(data=[["1_0", "1", True, 1]], columns=["row_id", "game_id", "end_of_game", "score"]).to_parquet(
        "/kaggle/working/submission.parquet", index=False)
    print("commit run: dummy submission.parquet written; the jar plays in the competition rerun")
'''


def cell(src):
    return {"cell_type": "code", "metadata": {"trusted": True}, "outputs": [], "execution_count": None, "source": src}


def main():
    compile(AGENT, "my_agent.py", "exec")
    compile(RUN, "run.py", "exec")
    nb = {"metadata": {"kernelspec": {"language": "python", "display_name": "Python 3", "name": "python3"},
                       "language_info": {"name": "python"},
                       "kaggle": {"accelerator": "none", "isInternetEnabled": False, "isGpuEnabled": False,
                                  "language": "python", "sourceType": "notebook"}},
          "nbformat_minor": 4, "nbformat": 4,
          "cells": [{"cell_type": "markdown", "metadata": {}, "source":
                     "# THE JAR AGENT v1 for ARC-AGI-3\n\nExact memory of every move (the recall jar, relate law), "
                     "rules carried across levels, chains through remembered moves, clocks ignored. No model, no "
                     "gradients."}, cell(RUN)]}
    (ROOT / "notebooks" / "jar_submission.ipynb").write_text(json.dumps(nb, indent=1))
    payload = base64.b64encode(zlib.compress(RUN.encode(), 9)).decode()
    line = f'import base64,zlib;exec(zlib.decompress(base64.b64decode("{payload}")).decode())'
    (ROOT / "notebooks" / "jar_oneliner.txt").write_text(line)
    print(f"jar_submission.ipynb written; one-liner {len(line):,} characters")


if __name__ == "__main__":
    main()
