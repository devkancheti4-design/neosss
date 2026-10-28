"""Evaluate agent/my_agent.py on public games: levels, actions, per-game score; JSON to stdout file.
   .venv/bin/python scripts/jar_eval.py [games|all] [max_actions] [out.json] [debug]"""
import importlib.util, json, logging, sys, time
from pathlib import Path
ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "vendor" / "ARC-AGI-3-Agents"))
logging.disable(logging.CRITICAL)
import arc_agi
from arc_agi import OperationMode
spec = importlib.util.spec_from_file_location("ua", ROOT / "agent" / "my_agent.py"); mod = importlib.util.module_from_spec(spec); spec.loader.exec_module(mod)
games = sys.argv[1] if len(sys.argv) > 1 else "all"
cap = int(sys.argv[2]) if len(sys.argv) > 2 else 3000
out = sys.argv[3] if len(sys.argv) > 3 else None
debug = len(sys.argv) > 4
arc = arc_agi.Arcade(operation_mode=OperationMode.NORMAL)
ids = [e.game_id.split("-")[0] for e in arc.get_environments()]
if games != "all":
    ids = [g for g in ids if g in games.split(",")]
mod.MyAgent.MAX_ACTIONS = cap
res = {}
for gid in ids:
    env = arc.make(gid)
    a = mod.MyAgent(card_id="local", game_id=gid, agent_name=f"jar.{gid}", ROOT_URL="http://localhost", record=False, arc_env=env, tags=[])
    if debug:
        orig = a.choose_action
        def ca(frames, latest, orig=orig, a=a):
            act = orig(frames, latest)
            print(f"{a.action_counter:4d} lvl {latest.levels_completed} {latest.state.name:13s} -> {act.name} {getattr(act, 'reasoning', '')} | screens {len(a.cands)} mask {0 if a.mask is None else int(a.mask.sum())}")
            return act
        a.choose_action = ca
    t0 = time.time(); a.main()
    f = a.frames[-1]
    res[gid] = {"levels": max(x.levels_completed for x in a.frames), "final_levels": f.levels_completed, "win_levels": f.win_levels, "actions": a.action_counter, "state": f.state.name,
                "screens": len(a.cands), "exhausted": a.exhausted, "seconds": round(time.time() - t0, 1)}
    print(gid, res[gid], flush=True)
sc = arc.get_scorecard()
try:
    d = json.loads(sc.model_dump_json()) if hasattr(sc, "model_dump_json") else {}
except Exception:
    d = {}
for card in (d.get("environments") or d.get("cards") or []):
    pass
res["_score"] = getattr(sc, "score", None)
print("score", res["_score"])
if out:
    json.dump({"results": res, "scorecard": d}, open(out, "w"), indent=1, default=str)
