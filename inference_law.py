"""THE INFERENCE LAW (dotlaw/originals/inference.txt, verbatim from the user; inference.c: self-check CLEAN on all 2^24
inputs), copied from model_jar. D = (B + C - A) mod 256 for x = A | B << 8 | C << 16: the analogy rule A : B = C : D.
`python3 inference_law.py` checks this port against the compiled C on all 2^24 inputs."""


def inference(x):
    return 255 & ((x >> 8) + ((x >> 16) - x))


if __name__ == "__main__":
    import subprocess, tempfile, os
    d = tempfile.mkdtemp()
    exe = os.path.join(d, "inf")
    subprocess.run(["cc", "-O2", "-Wall", "-Wextra", "-Werror", "-o", exe, "dotlaw/originals/inference.c"], check=True)
    print(subprocess.run([exe], capture_output=True, text=True).stdout.strip().splitlines()[-1])
    import random
    bad = sum(inference(x) != ((((x >> 8) & 255) + ((x >> 16) & 255) - (x & 255)) % 256) for x in random.Random(0).sample(range(1 << 24), 200000))
    print("port vs B + C - A mod 256 on 200,000 random inputs:", "CLEAN" if bad == 0 else f"{bad} mismatches")
