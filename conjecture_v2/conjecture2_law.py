"""THE CONJECTURE LAW v2 (Python port of conjecture2.c, every expression verbatim). For ONE dream cell d at ONE judging round.
x = CAND | HELD<<1 | DERIVES<<2 | CONTRA<<3 | FITS<<4 | GAIN<<5 | CORROB<<6 | ENDURED<<7.
Acts FOLLOW 0, HOLD 1, ADMIT 2, REJECT 3, CONFIRM 4, REFUTE 5, EXPIRE 6.  Check: python3 conjecture_law.py"""
FOLLOW, HOLD, ADMIT, REJECT, CONFIRM, REFUTE, EXPIRE = range(7)
NAMES = ['FOLLOW', 'HOLD', 'ADMIT', 'REJECT', 'CONFIRM', 'REFUTE', 'EXPIRE']
def conjecture2_act(obs):
    x = obs & 0xFF
    R_FOLLOW = lambda x: (1 - (x & 1))
    R_REFUTE = lambda x: (x & (2 & (x >> 2)))
    R_REJECTC = lambda x: (4 & (x >> 1))
    R_CONFD = lambda x: ((x & (1 << 2)) + (x & (1 << 2)))
    R_ADMIT = lambda x: ((x & 16) - (x & (16 & (x << 3))))
    R_REJECTN = lambda x: (32 - (32 & (x << 4)))
    R_EXPIREY = lambda x: (64 - (64 & ((x << 2) | (x >> 1))))
    R_HOLDM = lambda x: (128 - (128 & (x << 3)))
    R_CONFGC = lambda x: (256 & ((x << 2) & (x << 3)))
    R_CONFEN = lambda x: ((0 - (512 & (x - (1 << 5)))) + (512 & ((x << 2) - (512 >> 2))))
    ACT_OF = lambda x: (((4 & (0 - ((x) ^ 2))) - (4 & (((x) - 1) >> 31))) + (((0 - ((1 - ((x) ^ 2)) >> 31)) ^ (1 & ((x) + (((x) - 9) >> 31)))) + (((x) - (2 & ((x) - ((x) >> 1)))) ^ ((x) & (1 | ((5 - (x)) >> 31))))))
    mask = R_FOLLOW(x) | R_REFUTE(x) | R_REJECTC(x) | R_CONFD(x) | R_ADMIT(x) | R_REJECTN(x) | R_EXPIREY(x) | R_HOLDM(x) | R_CONFGC(x) | R_CONFEN(x) | 1024
    emit = mask & -mask
    return ACT_OF(emit.bit_length() - 1)
TABLE = [conjecture2_act(x) for x in range(256)]
if __name__ == "__main__":
    import os, subprocess
    here = os.path.dirname(os.path.abspath(__file__))
    import ctypes, tempfile
    d = tempfile.mkdtemp(); src = open(os.path.join(here, 'conjecture2.c')).read().replace('int main(void){', 'int main_selfcheck(void){')
    open(d + '/l.c', 'w').write(src); subprocess.run(['cc', '-O2', '-fwrapv', '-shared', '-o', d + '/l.so', d + '/l.c'], check=True)
    lib = ctypes.CDLL(d + '/l.so'); bad = sum(lib.conjecture2_act(x) != TABLE[x] for x in range(256))
    print("port vs compiled C on all 256 words:", 256 - bad, "/256 equal", "-- EQUAL" if bad == 0 else "-- MISMATCH")
