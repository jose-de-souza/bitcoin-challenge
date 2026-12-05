#!/usr/bin/env python3
"""
monkey.py -- the infinite-monkey ECDLP guesser.

Draws uniformly-random scalars d in [1, n) and checks whether d*G == Q for the
challenge curves. It CANNOT succeed in any human timescale (secp256k1 needs
~2^127 guesses for even odds; qsecp1024k1 ~2^511). It is a deliberate, honest
demonstration of the size of the search space.

It guesses non-stop and appends a heartbeat row to results/attempts.csv. By
default it logs every 5 seconds; set MONKEY_DAILY=1 to log only a ~2-second
window once per day (because, frankly, that is all the progress there is).

    python solver/monkey.py [both|secp256k1|qsecp1024k1]

Stop it with Ctrl-C. A found.txt appears at the repo root the instant it (never)
wins.
"""
import os, sys, csv, time, signal, random, datetime, traceback
HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, HERE)
import ec
import params

TARGETS = {"secp256k1": params.secp256k1, "qsecp1024k1": params.qsecp1024k1}
mode = sys.argv[1] if len(sys.argv) > 1 else "both"
curves = ["secp256k1", "qsecp1024k1"] if mode == "both" else [mode]
if any(c not in TARGETS for c in curves):
    print("usage: monkey.py [both|secp256k1|qsecp1024k1]"); sys.exit(2)

WEIGHTS = {"secp256k1": 20, "qsecp1024k1": 1}          # favor faster 256-bit mults
pick = [c for c in curves for _ in range(WEIGHTS[c])]

CSV_PATH = os.path.join(ROOT, "results", "attempts.csv")
FOUND_PATH = os.path.join(ROOT, "found.txt")
ERR_PATH = os.path.join(HERE, "monkey.err")
os.makedirs(os.path.dirname(CSV_PATH), exist_ok=True)

DAILY = os.environ.get("MONKEY_DAILY") == "1"
HEARTBEAT_SECONDS = 2.0
LOG_WINDOW_SECONDS = 2.0 if DAILY else 1e18           # always "in window" unless daily
LOG_PERIOD_SECONDS = 86400.0
HEARTBEAT_EVERY = 2.0 if DAILY else 5.0

ctx = {}
for c in curves:
    cp = TARGETS[c]
    ctx[c] = dict(C=ec.Curve(cp["a"], cp["b"], cp["p"]), G=(cp["Gx"], cp["Gy"]),
                  Q=(cp["Qx"], cp["Qy"]), Qx_hex=f"{cp['Qx']:x}", n=cp["n"],
                  attempts=0, best_nib=-1, best_d=None)

rng = random.SystemRandom()
start = time.time(); total = 0; last_hb = -1e9
last_curve = ""; last_d = 0; _running = True


def _stop(*_):
    global _running
    _running = False
signal.signal(signal.SIGTERM, _stop)
signal.signal(signal.SIGINT, _stop)


def iso_now():
    return datetime.datetime.now().astimezone().isoformat(timespec="seconds")


def header():
    if not os.path.exists(CSV_PATH) or os.path.getsize(CSV_PATH) == 0:
        with open(CSV_PATH, "w", newline="") as f:
            csv.writer(f).writerow(
                ["timestamp", "elapsed_s", "total_attempts", "rate_per_s",
                 "secp256k1_attempts", "qsecp1024k1_attempts", "last_curve",
                 "last_d_hex", "best_curve", "best_match_nibbles", "best_d_hex", "found"])


def best():
    bc, bn, bd = "", -1, None
    for c in curves:
        if ctx[c]["best_nib"] > bn:
            bc, bn, bd = c, ctx[c]["best_nib"], ctx[c]["best_d"]
    return bc, bn, bd


def heartbeat(found=False):
    el = time.time() - start
    bc, bn, bd = best()
    with open(CSV_PATH, "a", newline="") as f:
        csv.writer(f).writerow(
            [iso_now(), f"{el:.1f}", total, f"{total/el if el else 0:.1f}",
             ctx.get("secp256k1", {}).get("attempts", 0),
             ctx.get("qsecp1024k1", {}).get("attempts", 0),
             last_curve, f"{last_d:x}", bc, bn, (f"{bd:x}" if bd is not None else ""), int(found)])
        f.flush(); os.fsync(f.fileno())


header(); heartbeat()
try:
    while _running:
        c = pick[int(rng.random() * len(pick))]
        st = ctx[c]
        d = rng.randrange(1, st["n"])
        P = st["C"].mul(d, st["G"])
        st["attempts"] += 1; total += 1; last_curve, last_d = c, d
        if P is not None:
            xh = f"{P[0]:x}".zfill(len(st["Qx_hex"]))
            k = 0
            for u, v in zip(xh, st["Qx_hex"]):
                if u == v:
                    k += 1
                else:
                    break
            if k > st["best_nib"]:
                st["best_nib"] = k; st["best_d"] = d
            if P == st["Q"]:
                with open(FOUND_PATH, "w") as f:
                    f.write(f"MONKEY WON (impossible)\ntime={iso_now()} curve={c}\nd={d}\nd_hex={d:x}\n")
                heartbeat(found=True); print("FOUND!", c, hex(d)); break
        now = time.time(); el = now - start
        in_window = (el % LOG_PERIOD_SECONDS) < LOG_WINDOW_SECONDS
        if in_window and (now - last_hb >= HEARTBEAT_EVERY):
            heartbeat(); last_hb = now
except Exception:
    with open(ERR_PATH, "a") as f:
        f.write(f"[{iso_now()}] {traceback.format_exc()}\n")
    raise
finally:
    heartbeat()
    print(f"monkey stopped after {total} attempts ({time.time()-start:.0f}s).")
