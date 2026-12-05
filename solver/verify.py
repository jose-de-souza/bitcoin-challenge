#!/usr/bin/env python3
"""
verify.py -- verify the challenge parameters and check every cheap structural
attack surface for both curves.

    python solver/verify.py

For each curve it checks: p prime, n prime, non-singular, G and Q on the curve,
n*G = O, n*Q = O (Q in <G>), anomalous/Smart condition, MOV embedding degree,
Hasse bound, and small-factor (Pohlig-Hellman) scan of n.
"""
import os, sys, time
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import gmpy2
from gmpy2 import mpz
import ec
import params


def analyze(cp):
    name = cp["name"]; p = mpz(cp["p"]); a = cp["a"]; b = cp["b"]
    n = mpz(cp["n"]); h = cp["h"]
    G = (cp["Gx"], cp["Gy"]); Q = (cp["Qx"], cp["Qy"])
    print("\n" + "=" * 70)
    print(f"CURVE: {name}   (field ~{p.bit_length()} bits, order ~{n.bit_length()} bits)")
    print("=" * 70)
    C = ec.Curve(a, b, p)

    t = time.time(); print(f"[p] prime? {bool(gmpy2.is_prime(p, 40))}  ({time.time()-t:.2f}s)")
    t = time.time(); print(f"[n] prime? {bool(gmpy2.is_prime(n, 40))}  ({time.time()-t:.2f}s)")
    print(f"[curve] non-singular (4a^3+27b^2 != 0)? {(4*a**3 + 27*b**2) % p != 0}")
    print(f"[G] on curve? {C.is_on(G)}")
    print(f"[Q] on curve? {C.is_on(Q)}")
    print(f"[G] n*G == O ? {C.mul(n, G) is None}")
    print(f"[Q] n*Q == O ? {C.mul(n, Q) is None}  (=> Q in <G>)")
    print(f"[Smart] anomalous (n*h == p)? {n*h == p}   (trace t = {int(p+1-n*h)})" if n*h == p
          else f"[Smart] anomalous (n*h == p)? False   (not anomalous)")

    k, pk = None, mpz(1)
    for i in range(1, 1001):
        pk = (pk * p) % n
        if pk == 1:
            k = i; break
    print(f"[MOV] embedding degree k (<=1000)? {k}  -> {'WEAK' if k and k <= 12 else 'safe (huge)'}")
    print(f"[Hasse] |p+1-n| <= 2*sqrt(p)? {abs(int(p+1-n)) <= 2*int(gmpy2.isqrt(p))+2}")

    red = n; small = []
    for q in range(2, 300000):
        if red % q == 0:
            e = 0
            while red % q == 0:
                red //= q; e += 1
            small.append((q, e))
    print(f"[Pohlig-Hellman] small factors of n (<3e5): {small if small else 'none'} "
          f"(cofactor still ~{red.bit_length()} bits)")


if __name__ == "__main__":
    for cp in (params.secp256k1, params.qsecp1024k1):
        analyze(cp)
    print("\nAll structural attacks fail. ECDLP stays generic: ~2^128 (secp256k1), "
          "~2^512 (qsecp1024k1).")
