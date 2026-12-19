"""THE CONJECTURE LAW (Python port of conjecture.c, every expression verbatim). For ONE dream cell d at ONE judging round.
x = CAND | HELD<<1 | DERIVES<<2 | CONTRA<<3 | FITS<<4 | GAIN<<5 | SUPPORT<<6 | STALE<<7.
Acts FOLLOW 0, HOLD 1, ADMIT 2, REJECT 3, CONFIRM 4, REFUTE 5, EXPIRE 6.  Check: python3 conjecture_law.py"""
FOLLOW, HOLD, ADMIT, REJECT, CONFIRM, REFUTE, EXPIRE = range(7)
NAMES = ['FOLLOW', 'HOLD', 'ADMIT', 'REJECT', 'CONFIRM', 'REFUTE', 'EXPIRE']
def conjecture_act(obs):
    x = obs & 0xFF
    R_FOLLOW = lambda x: (1 - (x & 1))
    R_REFUTE = lambda x: (x & (2 & (x >> 2)))
    R_REJECTC = lambda x: (4 & (x >> 1))
    R_CONFD = lambda x: ((x & (1 << 2)) + (x & (1 << 2)))
    R_ADMIT = lambda x: ((x & 16) - (x & (16 & (x << 3))))
    R_REJECTN = lambda x: (32 - (32 & (x << 4)))
    R_EXPIREN = lambda x: ((64 & (x << 5)) - (64 & ((x << 2) & (x << 5))))
    R_CONFE = lambda x: ((x & 128) ^ (128 & (x + (1 << 5))))
    R_EXPIRES = lambda x: ((x & (256 >> 1)) + (x & (256 >> 1)))
    ACT_OF = lambda x: (((4 & (1 + ((x) >> 1))) ^ (((x) << 2) & ((x) ^ 4))) + (((1 & ((x) + ((x) >> 1))) + ((((x) ^ 6) - 1) >> 31)) + ((2 & ((x) + (((x) - 7) >> 31))) ^ (2 & ((x) | (((x) + 7) >> 1))))))
    mask = R_FOLLOW(x) | R_REFUTE(x) | R_REJECTC(x) | R_CONFD(x) | R_ADMIT(x) | R_REJECTN(x) | R_EXPIREN(x) | R_CONFE(x) | R_EXPIRES(x) | 512
    emit = mask & -mask
    return ACT_OF(emit.bit_length() - 1)
TABLE = [conjecture_act(x) for x in range(256)]
if __name__ == "__main__":
    import os, subprocess
    here = os.path.dirname(os.path.abspath(__file__))
    import ctypes, tempfile
    d = tempfile.mkdtemp(); src = open(os.path.join(here, 'conjecture.c')).read().replace('int main(void){', 'int main_selfcheck(void){')
    open(d + '/l.c', 'w').write(src); subprocess.run(['cc', '-O2', '-fwrapv', '-shared', '-o', d + '/l.so', d + '/l.c'], check=True)
    lib = ctypes.CDLL(d + '/l.so'); bad = sum(lib.conjecture_act(x) != TABLE[x] for x in range(256))
    print("port vs compiled C on all 256 words:", 256 - bad, "/256 equal", "-- EQUAL" if bad == 0 else "-- MISMATCH")
