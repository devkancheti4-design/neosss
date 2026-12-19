"""Device-independent net: Qwen2.5 forward pass whose result is the same bits on ANY IEEE-754 machine (CPU, GPU, phone, browser).
How: every matrix sum is an EXACT integer sum held in float64 (weights int16 per row, activations snapped to 20-bit integers with a
power-of-two scale, all sums < 2^53), so summation order, threads, BLAS, SIMD and FMA cannot change it. Everything else uses only
+ - * / sqrt (correctly rounded by IEEE-754) and ldexp/frexp/rint (exact); exp, sin, cos are our own fixed polynomials, not libm.
Probabilities become integer counts with int64 arithmetic. Drop-in for roundtrip.Net: step(t), cdf().
Env: EXACT_SCRAMBLE=1 sums every matrix product in a random chunk order without BLAS (stands in for 'another device')."""
import json, math, os
import numpy as np

Q = 20                                      # activation integer bits
W_BITS = 15                                 # weight integer bits (int16)
TOT = 1 << 30
SCRAMBLE = os.environ.get("EXACT_SCRAMBLE") == "1"
LOWMEM = os.environ.get("EXACT_LOWMEM") == "1"   # weights kept as int16 (2 bytes) and widened to float64 a block at a time: same bits, ~1/4 the memory
_BLK = 256
_rng = np.random.default_rng(int(os.environ.get("EXACT_SEED", "1")))

# ---------- deterministic elementary functions (only + - * / and exact ldexp/frexp/floor/rint) ----------
_LOG2E = 1.4426950408889634; _LN2 = 0.6931471805599453
_EC = [1.0 / math.factorial(k) for k in range(18)]
_TWO_PI = 6.283185307179586
_SC = [(-1.0) ** k / math.factorial(2 * k + 1) for k in range(17)]
_CC = [(-1.0) ** k / math.factorial(2 * k) for k in range(17)]


def dexp(x):
    x = np.clip(np.asarray(x, np.float64), -740.0, 700.0)
    t = x * _LOG2E; n = np.floor(t); g = (t - n) * _LN2
    p = np.full_like(g, _EC[-1])
    for c in _EC[-2::-1]:
        p = p * g + c
    return np.ldexp(p, n.astype(np.int64))


def dsincos(a):
    r = a - np.rint(a / _TWO_PI) * _TWO_PI; r2 = r * r
    s = np.full_like(r, _SC[-1]); c = np.full_like(r, _CC[-1])
    for k in range(len(_SC) - 2, -1, -1):
        s = s * r2 + _SC[k]; c = c * r2 + _CC[k]
    return s * r, c


# ---------- exact integer linear algebra in float64 ----------
def snap(x, bits=Q):
    """x -> (integers < 2^bits, power-of-two exponent s) with x ~= ints * 2^-s; deterministic (max, frexp, ldexp, rint are exact)."""
    m = float(np.max(np.abs(x))) if x.size else 0.0
    s = 0 if m == 0 else bits - math.frexp(m)[1]
    return np.rint(np.ldexp(x, s)), s


def imatvec(Wi, x):
    """exact integer matrix-vector product (all partial sums < 2^53, so any order gives the same answer)"""
    if not SCRAMBLE:
        return Wi @ x
    n = x.shape[0]; cuts = np.sort(_rng.choice(np.arange(1, n), size=min(7, n - 1), replace=False)); parts = np.split(np.arange(n), cuts)
    y = np.zeros(Wi.shape[0])
    for ix in _rng.permutation(len(parts)):
        p = parts[ix]; y = y + np.einsum("ij,j->i", Wi[:, p], x[p], optimize=False)
    return y


class Lin:
    def __init__(s, w, b=None):
        if LOWMEM:   # same integers, built a block of rows at a time (no full float64 copy)
            m = np.max(np.abs(w), axis=1).astype(np.float64); e = np.frexp(m)[1]
            s.sw = np.where(m == 0, 0, W_BITS - e).astype(np.int64); s.W = np.empty(w.shape, np.int32)
            for r in range(0, w.shape[0], 1024):
                s.W[r:r + 1024] = np.rint(np.ldexp(w[r:r + 1024].astype(np.float64), s.sw[r:r + 1024, None]))
            if np.max(np.abs(s.W)) <= 32767:
                s.W = s.W.astype(np.int16)
            s.b = None if b is None else np.asarray(b, np.float64)
            return
        w = np.asarray(w, np.float64); m = np.max(np.abs(w), axis=1)
        e = np.frexp(m)[1]; s.sw = np.where(m == 0, 0, W_BITS - e).astype(np.int64)
        s.W = np.rint(np.ldexp(w, s.sw[:, None])); assert np.max(np.abs(s.W)) <= 2 ** W_BITS
        s.b = None if b is None else np.asarray(b, np.float64)


    def mv(s, xi):
        if not LOWMEM:
            return imatvec(s.W, xi)
        n = s.W.shape[0]; y = np.empty(n); buf = np.empty((min(_BLK, n), s.W.shape[1]))
        for r in range(0, n, _BLK):
            e = min(r + _BLK, n); b = buf[:e - r]; np.copyto(b, s.W[r:e], casting="unsafe"); y[r:e] = imatvec(b, xi)
        return y

    def __call__(s, x):
        xi, sx = snap(x); y = np.ldexp(s.mv(xi), -(sx + s.sw))
        return y if s.b is None else y + s.b


def rmsnorm(x, w, eps):
    xi, sx = snap(x); ss = float(np.sum(xi * xi))          # exact: < 2^40 * n
    ms = math.ldexp(ss, -2 * sx) / x.shape[0]
    r = 1.0 / math.sqrt(ms + eps)
    return np.ldexp(xi, -sx) * r * w


class ExactQwen:
    def __init__(s, model_dir):
        from safetensors.numpy import load_file
        import glob
        cfg = json.load(open(f"{model_dir}/config.json")); s.cfg = cfg
        fh = {}
        for f in sorted(glob.glob(f"{model_dir}/*.safetensors")):
            from safetensors import safe_open
            h = safe_open(f, "pt")
            for k in h.keys():
                fh[k] = h
        g = lambda k: fh[k].get_tensor(k).float().numpy()
        T = fh
        s.H, s.nh, s.nkv = cfg["hidden_size"], cfg["num_attention_heads"], cfg["num_key_value_heads"]; s.hd = s.H // s.nh
        s.eps = cfg["rms_norm_eps"]; s.L = cfg["num_hidden_layers"]; s.V = cfg["vocab_size"]
        e = g("model.embed_tokens.weight"); s.emb = e.astype(np.float32 if LOWMEM else np.float64)   # bf16 values: exact in float32
        s.layers = []
        for i in range(s.L):
            p = f"model.layers.{i}."
            s.layers.append(dict(
                n1=g(p + "input_layernorm.weight").astype(np.float64), n2=g(p + "post_attention_layernorm.weight").astype(np.float64),
                q=Lin(g(p + "self_attn.q_proj.weight"), g(p + "self_attn.q_proj.bias")), k=Lin(g(p + "self_attn.k_proj.weight"), g(p + "self_attn.k_proj.bias")),
                v=Lin(g(p + "self_attn.v_proj.weight"), g(p + "self_attn.v_proj.bias")), o=Lin(g(p + "self_attn.o_proj.weight")),
                gate=Lin(g(p + "mlp.gate_proj.weight")), up=Lin(g(p + "mlp.up_proj.weight")), down=Lin(g(p + "mlp.down_proj.weight"))))
        s.norm = g("model.norm.weight").astype(np.float64)
        s.head = Lin(g("lm_head.weight") if "lm_head.weight" in fh else e); del e
        theta = cfg.get("rope_theta", 1e6); half = s.hd // 2
        s.inv_freq = dexp(-(np.arange(half, dtype=np.float64) * 2.0 / s.hd) * math.log(theta))


class Net:
    """one token at a time; identical bits on every IEEE-754 device"""
    M = None

    def __init__(s, first=None):
        from roundtrip import NL
        M = Net.M; s.M = M; s.T = 0; cap = 256
        s.Vc = np.zeros((M.L, cap, M.nkv, M.hd)); s.Ki = np.zeros((M.L, cap, M.nkv, M.hd)); s.Ks = np.zeros((M.L, cap, M.nkv), np.int64)
        s.past = None; s.step(NL if first is None else first)

    def _grow(s):
        for a in ("Vc", "Ki", "Ks"):
            x = getattr(s, a); y = np.zeros((x.shape[0], 2 * x.shape[1]) + x.shape[2:], x.dtype); y[:, :x.shape[1]] = x; setattr(s, a, y)

    def step(s, t):
        M = s.M; pos = s.T
        if pos >= s.Vc.shape[1]:
            s._grow()
        sn, cs = dsincos(pos * M.inv_freq); half = M.hd // 2; rep = M.nh // M.nkv
        rope = lambda x: np.concatenate([x[..., :half] * cs - x[..., half:] * sn, x[..., half:] * cs + x[..., :half] * sn], -1)
        h = M.emb[t].astype(np.float64)
        for i, Ly in enumerate(M.layers):
            x = rmsnorm(h, Ly["n1"], M.eps)
            q = rope(Ly["q"](x).reshape(M.nh, M.hd)); k = rope(Ly["k"](x).reshape(M.nkv, M.hd)); v = Ly["v"](x).reshape(M.nkv, M.hd)
            s.Vc[i, pos] = v
            for j in range(M.nkv):
                ki, ks = snap(k[j]); s.Ki[i, pos, j] = ki; s.Ks[i, pos, j] = ks
            att = np.zeros((M.nh, M.hd))
            for hh in range(M.nh):
                j = hh // rep; qi, qs = snap(q[hh])
                sc = np.ldexp(s.Ki[i, :pos + 1, j] @ qi, -(qs + s.Ks[i, :pos + 1, j])) / 8.0        # exact dot per position
                e = dexp(sc - np.max(sc)); ei = np.rint(np.ldexp(e, 30)); S = float(np.sum(ei))        # exact sum
                pi = np.rint(np.ldexp(ei / S, 24))                                                      # p on a 2^-24 grid
                vv = s.Vc[i, :pos + 1, j]; vi, vs = snap(vv)                                            # common exponent over positions
                att[hh] = np.ldexp(pi @ vi, -(24 + vs))                                                 # exact: sum p_int*v_int < 2^45
            h = h + Ly["o"](att.reshape(-1))
            x = rmsnorm(h, Ly["n2"], M.eps); gt = Ly["gate"](x)
            h = h + Ly["down"](gt / (1.0 + dexp(-gt)) * Ly["up"](x))
        s.logits = M.head(rmsnorm(h, M.norm, M.eps)); s.T += 1

    def cdf(s):
        l = s.logits; e = dexp(l - np.max(l)); ei = np.rint(np.ldexp(e, 32)).astype(np.int64)
        S = int(ei.sum()); V = ei.shape[0]
        f = (ei * (TOT - V)) // S + 1                                                                    # int64, < 2^62
        return np.concatenate([[0], np.cumsum(f)])


# ---------- 16-bit weight file: written once, then memory-mapped (what a phone would ship and load) ----------
_LIN = ("q", "k", "v", "o", "gate", "up", "down")


def save16(M, d):
    os.makedirs(d, exist_ok=True); meta = dict(cfg=M.cfg)
    def put(name, a):
        np.save(f"{d}/{name}.npy", a)
    put("emb", M.emb.astype(np.float32)); put("norm", M.norm); put("inv_freq", M.inv_freq); put("head_W", M.head.W); put("head_sw", M.head.sw)
    for i, Ly in enumerate(M.layers):
        put(f"{i}_n1", Ly["n1"]); put(f"{i}_n2", Ly["n2"])
        for k in _LIN:
            put(f"{i}_{k}_W", Ly[k].W); put(f"{i}_{k}_sw", Ly[k].sw)
            if Ly[k].b is not None:
                put(f"{i}_{k}_b", Ly[k].b)
    json.dump(meta, open(f"{d}/meta.json", "w"))


class _L16(Lin):
    def __init__(s, W, sw, b):
        s.W, s.sw, s.b = W, sw, b


class ExactQwen16:
    """loads the 16-bit file memory-mapped; same integers as ExactQwen, so the same bits"""
    def __init__(s, d):
        ld = lambda n: np.load(f"{d}/{n}.npy", mmap_mode="r")
        cfg = json.load(open(f"{d}/meta.json"))["cfg"]; s.cfg = cfg
        s.H, s.nh, s.nkv = cfg["hidden_size"], cfg["num_attention_heads"], cfg["num_key_value_heads"]; s.hd = s.H // s.nh
        s.eps = cfg["rms_norm_eps"]; s.L = cfg["num_hidden_layers"]; s.V = cfg["vocab_size"]
        s.emb = ld("emb"); s.norm = np.array(ld("norm")); s.inv_freq = np.array(ld("inv_freq"))
        s.head = _L16(ld("head_W"), np.array(ld("head_sw")), None)
        s.layers = []
        for i in range(s.L):
            Ly = dict(n1=np.array(ld(f"{i}_n1")), n2=np.array(ld(f"{i}_n2")))
            for k in _LIN:
                b = np.array(ld(f"{i}_{k}_b")) if os.path.exists(f"{d}/{i}_{k}_b.npy") else None
                Ly[k] = _L16(ld(f"{i}_{k}_W"), np.array(ld(f"{i}_{k}_sw")), b)
            s.layers.append(Ly)
