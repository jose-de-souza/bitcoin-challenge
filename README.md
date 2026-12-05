<!-- banner -->
![bitcoin-challenge](docs/img/banner.svg)

<p align="center">
  <img alt="License: MIT" src="https://img.shields.io/badge/License-MIT-39c07a.svg">
  <img alt="Python 3.9+" src="https://img.shields.io/badge/python-3.9%2B-5aa6e8.svg">
  <img alt="secp256k1" src="https://img.shields.io/badge/secp256k1-128--bit-e3b23c.svg">
  <img alt="qsecp1024k1" src="https://img.shields.io/badge/qsecp1024k1-512--bit-e3b23c.svg">
  <img alt="Verdict" src="https://img.shields.io/badge/verdict-no%20classical%20break-e5603f.svg">
</p>

# bitcoin-challenge

An honest, reproducible run at the **"K1" classical cryptographic challenge**: recover the private scalar `d` such that `Q = dG` on two elliptic curves, using only classical computation.

**Spoiler, with receipts: you can't.** Both curves are cryptographically sound, and recovering `d` reduces to the generic elliptic-curve discrete-log problem — about `2^128` operations for secp256k1 and about `2^512` for qsecp1024k1. This repo contains the challenge, a self-contained solver that *proves it works* on small curves, the full verification of every known attack surface, and the eye-watering numbers that explain why the real targets are untouchable.

---

## The challenge

A public post on X offered a **$250M wager** that no AI or quantum computer could break Bitcoin's curve `secp256k1`, or a custom 1024-bit curve `qsecp1024k1`. The task card, `K1`, asks the solver to recover `d` from a public point `Q = dG`, with no known private scalar used to generate it.

![The K1 challenge](challenge/challenge.jpeg)

Both curves are the Koblitz form **`y² = x³ + 7 (mod p)`** with cofactor `h = 1`. Full, machine-checked parameters are in [`challenge/K1-challenge.md`](challenge/K1-challenge.md) and as JSON in [`challenge/`](challenge).

| Curve | Field | Claimed security | What it is |
|---|---|---|---|
| **secp256k1** | 256-bit prime | 128-bit | the real curve securing Bitcoin |
| **qsecp1024k1** | 1024-bit prime | 512-bit | a synthetic "quantum-hardened" curve |

---

## Why this is impossible to break

The best known classical attack on a well-formed curve is **Pollard's rho**: a pseudo-random walk that takes about `√n` steps, where `n` is the (prime) group order. There is no shortcut — see [the red-team results](#red-team--every-known-attack-surface) below. So the question becomes: how big is `√n`, really?

![Why this can never be brute-forced](docs/img/feasibility.svg)

| Curve | Operations to break | One fast machine (10⁹ ops/s) | The entire planet (10²⁷ ops/s) |
|---|---|---|---|
| **secp256k1** | ~`2¹²⁸` ≈ 10³⁸ | ~**10²² years** | ~**10⁴ years** |
| **qsecp1024k1** | ~`2⁵¹²` ≈ 10¹⁵⁴ | ~**10¹³⁷ years** | ~**10¹¹⁹ years** |

Put that next to some physical yardsticks:

- The universe is **~1.38 × 10¹⁰ years** old. secp256k1 on a single machine would take a **trillion times a trillion** times longer than that.
- There are **~10⁸⁰ atoms** in the observable universe. The secp256k1 key space (~10⁷⁷) is about **0.12% of every atom in existence**.
- Give a random guesser **every computer on Earth** (10¹⁸ guesses/second) and run it for the **whole age of the universe**: the chance of a single secp256k1 hit is still about **4 × 10⁻⁴²**.

### The odds of simply guessing

Each random guess has a flat chance of being right. No "getting warmer."

- **secp256k1** — 1 in **1.16 × 10⁷⁷**. That is like winning a 1-in-292-million lottery jackpot **9 times in a row**, on 9 single tickets.
- **qsecp1024k1** — 1 in **1.37 × 10³⁰⁸**. About **36** jackpots in a row.

This repo includes an "infinite monkey" ([`solver/monkey.py`](solver/monkey.py)) that guesses non-stop to make the point concrete. In a 6-hour run it made ~2.7 million guesses and got nowhere. Expected time to a single secp256k1 hit at that rate: **~8.6 × 10⁶⁷ years**, roughly **6 × 10⁵⁷ times the age of the universe**.

> The bottleneck was never speed. It is the size of the space. You cannot out-compute `2^128`, let alone `2^512`.

---

## Red team — every known attack surface

A homemade curve is where a flaw would hide, so every classical ECDLP attack was checked against both curves (and independently re-run by a six-agent adversarial red team). The verdict was unanimous.

![Red-team scorecard](docs/img/attack-surfaces.svg)

| Attack | What it needs | Reality here | Verdict |
|---|---|---|:---:|
| **Pohlig-Hellman** | smooth group order | `n` is a single large prime (no factor via trial division to 10⁷, 98s Pollard-rho, or ECM) | ❌ blocked |
| **MOV / Frey-Rück** | small embedding degree | `k = ord_n(p) > 2,000,000` (break-even ≈ 135) | ❌ blocked |
| **Smart / SSSA** | anomalous curve (`#E = p`) | trace `t = p+1-n ≈ 2⁵¹²`, nowhere near 1 | ❌ blocked |
| **Weil descent / CM** | exploitable structure | prime field blocks descent; the `j=0` endomorphism gives only a √6 constant | ❌ blocked |
| **Small / structured key** | weak private scalar | none found (powers of two, brainwallet hashes, hash-to-curve, small multiples) | ❌ blocked |
| **Parameter fault** | bad transcription | parameters internally consistent; `Gy` sign only flips `d ↔ n−d` | ❌ blocked |

Full write-up with the exact numbers: **[`results/FINDINGS.md`](results/FINDINGS.md)**.

---

## The solver works (on curves you *can* break)

This isn't hand-waving. [`solver/solve.py`](solver/solve.py) generates small **prime-order** curves on the fly and recovers their secret key with baby-step/giant-step, verifying `Q = d·G` each time:

```
$ python solver/solve.py
SELF TEST — recover a known key on small prime-order curves
  p~2^10 (order 2^12): d=34     recovered=34     match=True
  p~2^12 (order 2^13): d=680    recovered=680    match=True
  p~2^14 (order 2^15): d=5650   recovered=5650   match=True
  p~2^16 (order 2^17): d=69202  recovered=69202  match=True
Self test: 4/4 keys recovered exactly.
```

The exact same code, pointed at the real targets, hits the `2^128` / `2^512` wall. The method is correct; the problem is just that big.

---

## Repository layout

```
bitcoin-challenge/
├── challenge/
│   ├── challenge.jpeg        # the original K1 challenge image
│   ├── K1-challenge.md       # readable, machine-checked parameter transcription
│   ├── secp256k1.json        # parameters (canonical SEC2)
│   └── qsecp1024k1.json      # parameters (synthetic 1024-bit curve)
├── solver/
│   ├── ec.py                 # self-contained EC arithmetic over Z/m
│   ├── params.py             # the verified challenge parameters
│   ├── verify.py             # checks every structural attack surface
│   ├── solve.py              # BSGS solver + self-test + bounded search
│   ├── monkey.py             # the infinite-monkey random guesser
│   └── requirements.txt
├── results/
│   ├── FINDINGS.md           # full verification + the scary numbers
│   └── attempts.csv          # a sample monkey run log
└── docs/img/                 # graphics
```

## Run it yourself

```bash
pip install -r solver/requirements.txt    # gmpy2, sympy

python solver/verify.py                    # verify params + all attack surfaces
python solver/solve.py                     # self-test + bounded search on the real target
python solver/monkey.py both               # the infinite monkey (Ctrl-C to stop)
```

---

## So what *would* break it?

A large, fault-tolerant **quantum** computer running **Shor's algorithm**, which solves the discrete-log problem in polynomial time. Breaking secp256k1 is estimated to need a few thousand logical qubits and millions of physical qubits; a 1024-bit curve needs several times more. Nothing remotely close exists today. That gap is the whole point of the original challenge, and this repo confirms there is no *classical* shortcut hiding in the parameters.

## Credits & disclaimer

- The `K1` challenge was posted publicly on X by **@EV_Trapper**. This repository is an **independent technical analysis** of a public challenge and is **not affiliated with or endorsed by** its author.
- Parameters were cross-checked against the open [`project-nakamoto`](https://github.com/dinehcodes/project-nakamoto) transcription. secp256k1 domain parameters are the canonical SEC2 constants.
- No private key was recovered, and the analysis asserts that none can be, classically.

## License

[MIT](LICENSE) © José Esteves de Souza Neto
