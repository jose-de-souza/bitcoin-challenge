#!/usr/bin/env python3
"""
solve.py -- discrete-log solver utilities for the K1 challenge curves.

- bsgs(...)         baby-step/giant-step search for d in Q = d*G over a bound.
- solve_target(...) bounded search on a real target (low range + high range n-d).
- self_test()       generates small prime-order curves on the fly and recovers
                    their private key, proving the machinery is correct with no
                    external data.

Running this file executes the self test, then demonstrates the (futile, by
design) bounded search against the real secp256k1 target.

    python solver/solve.py
"""
import os, sys, time, math, random
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import gmpy2
from gmpy2 import mpz
import ec
import params


def bsgs(C, G, Q, bound):
    """Return d in [0, bound) with Q = d*G via baby-step/giant-step, else None."""
    m = int(gmpy2.isqrt(mpz(bound))) + 1
    table = {}
    cur = None  # 0*G
    for j in range(m):
        key = cur[0] if cur is not None else -1
        if key not in table:
            table[key] = j
        cur = C.add(cur, G)
    neg_mG = C.neg(C.mul(m, G))
    gamma = Q
    for i in range(m + 1):
        key = gamma[0] if gamma is not None else -1
        if key in table:
            cand = i * m + table[key]
            if C.mul(cand, G) == Q:
                return cand
        gamma = C.add(gamma, neg_mG)
    return None


def solve_target(C, G, Q, n, bound, label=""):
    """Bounded search: small d in [0,bound), then near n (n-d small)."""
    print(f"[{label}] BSGS d in [0, 2^{math.log2(bound):.0f}) ...", flush=True)
    t = time.time()
    d = bsgs(C, G, Q, bound)
    if d is not None:
        print(f"  FOUND d = {hex(d)}  ({time.time()-t:.1f}s)")
        return d
    print(f"  not in low range ({time.time()-t:.1f}s); trying high range (n-d small)...", flush=True)
    e = bsgs(C, G, C.neg(Q), bound)
    if e is not None:
        print(f"  FOUND via high range: d = n - {e} = {hex(int(n-e))}")
        return int(n - e)
    print("  not found (expected: the real key is a uniform ~n-bit scalar).")
    return None


def _curve_order(a, b, p):
    """Count points on y^2=x^3+ax+b over F_p (small p only)."""
    cnt = 1  # point at infinity
    for x in range(p):
        cnt += 1 + gmpy2.jacobi((x * x * x + a * x + b) % p, p)
    return cnt


def _gen_prime_order_curve(bits, rng):
    """Find a small prime p with PRIME curve order for y^2=x^3+7, return a
    (p, G, n, known_d, Q) tuple where Q = known_d * G and ord(G) = n."""
    a, b = 0, 7
    lo = 1 << bits
    p = int(gmpy2.next_prime(lo + rng.randrange(lo)))
    for _ in range(400):
        if p % 3 == 1 or True:  # any prime is fine; just need prime order
            disc = (-16 * (4 * a ** 3 + 27 * b ** 2)) % p
            if disc != 0:
                n = _curve_order(a, b, p)
                if gmpy2.is_prime(n):
                    C = ec.Curve(a, b, p)
                    # pick a generator by lifting x = 1,2,3,...
                    for gx in range(1, p):
                        gy = ec.lift_x(gx, a, b, p)
                        if gy is not None and gy != 0:
                            G = (gx, gy)
                            d = rng.randrange(2, n)
                            Q = C.mul(d, G)
                            return p, C, G, n, d, Q
        p = int(gmpy2.next_prime(p))
    raise RuntimeError("no prime-order curve found (unlucky)")


def self_test(bit_sizes=(10, 12, 14, 16)):
    print("=" * 60 + "\nSELF TEST — recover a known key on small prime-order curves\n" + "=" * 60)
    rng = random.Random(20261204)
    ok = 0
    for bits in bit_sizes:
        p, C, G, n, d, Q = _gen_prime_order_curve(bits, rng)
        rec = bsgs(C, G, Q, n + 1)
        good = (rec == d) and (C.mul(rec, G) == Q)
        ok += int(good)
        print(f"  p~2^{bits:<2} (order 2^{n.bit_length()}): d={d}  recovered={rec}  match={good}")
    print(f"\nSelf test: {ok}/{len(bit_sizes)} keys recovered exactly.\n")
    return ok == len(bit_sizes)


if __name__ == "__main__":
    self_test()
    print("=" * 60 + "\nREAL TARGET — bounded search (demonstration; cannot succeed)\n" + "=" * 60)
    cp = params.secp256k1
    C = ec.Curve(cp["a"], cp["b"], cp["p"])
    G, Q, n = (cp["Gx"], cp["Gy"]), (cp["Qx"], cp["Qy"]), cp["n"]
    solve_target(C, G, Q, n, 1 << 20, "secp256k1")
    print("\nThe full key space is ~2^256. See results/FINDINGS.md for why no "
          "classical search can close that gap.")
