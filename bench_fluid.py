"""Race on the real clock: the fluid vs backprop, same real-time budget, MNIST and CIFAR-10."""
import json
import sys

import bench_live as bl
import bench_real as br
from fluid_tag import FluidTag

if __name__ == "__main__":
    out = {}
    for name in sys.argv[1:] or ["mnist", "cifar10"]:
        data = bl.to("cpu", br.load(name))
        out[name] = {}
        for label, fn in [("fluid (your design)", lambda: bl.run_live(data, cls=FluidTag)),
                          ("backprop, same architecture", lambda: bl.run_backprop(data, "same architecture")),
                          ("backprop MLP, end to end", lambda: bl.run_backprop(data, "end to end"))]:
            curve, test, info = fn()
            out[name][label] = {"curve": curve, "test": test}
            path = "  ".join(f"{int(t)}s {100 * a:.1f}" for t, a in curve)
            print(f"{name:8s} {label:30s} test {100 * test:5.2f}%   val over time: {path}   {info}", flush=True)
    json.dump(out, open("race_fluid.json", "w"))
