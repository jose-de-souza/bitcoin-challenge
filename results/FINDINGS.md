# Findings

**Bottom line: both curves are cryptographically sound. No classical attack recovers the private scalar `d` from the public point `Q`.** Recovering `d` reduces to the generic elliptic-curve discrete-log problem (ECDLP): about `2^128` operations for secp256k1 and about `2^512` for qsecp1024k1. No key was recovered, and none can be in any human timescale.

The toolkit in [`../solver`](../solver) was validated by recovering the private key on small prime-order curves generated on the fly (`solver/solve.py` self-test, 4/4 exact). Every claim below was produced by that toolkit (`gmpy2` / `sympy`), and the structural attacks were independently re-run by a six-agent adversarial red team, unanimous.

## 1. Parameter verification

| Check | Why it matters | secp256k1 | qsecp1024k1 |
|---|---|:---:|:---:|
| Field `p` prime | arithmetic is a real field | prime | prime |
| Order `n` prime | kills Pohlig-Hellman | prime | prime |
| Non-singular | not a degenerate curve | yes | yes |
| `G`, `Q` on curve | valid points | yes | yes |
| `n·G = O` | `G` has full prime order | yes | yes |
| `n·Q = O` | `Q ∈ ⟨G⟩`, so a solution exists | yes | yes |
| Not anomalous | blocks Smart's attack | yes | yes |
| Embedding degree | blocks MOV/pairing transfer | > 2·10⁶ | > 2·10⁶ |
| No small factors in `n` | no subgroup shortcut | none | none |
| Cofactor `h` | no small-subgroup leak | 1 | 1 |

## 2. Red team — every known attack surface

| Attack surface | Requires | Reality here | Verdict |
|---|---|---|:---:|
| Pohlig-Hellman | smooth group order | `n` is a single large prime (trial division to 10⁷, 98s Pollard-rho, ECM: no factor) | blocked |
| MOV / Frey-Rück | small embedding degree | `k = ord_n(p) > 2,000,000` (break-even ≈ 135) | blocked |
| Smart / SSSA | anomalous curve `#E = p` | trace `t = p+1-n ≈ 2^512`, not 1 | blocked |
| Weil descent / CM | exploitable structure | prime field blocks descent; `j = 0` GLV gives only a √6 constant | blocked |
| Small / structured key | weak private scalar | no small key, power of two, brainwallet hash, hash-to-curve, or small multiple of `G` | blocked |
| Parameter fault | bad transcription | parameters internally consistent; `Gy` sign only flips `d ↔ n−d` | blocked |

The one measurable effect is the curve's order-6 automorphism (`j = 0`), which gives Pollard-rho a `√6 ≈ 2.45×` (about 1.3-bit) constant speedup. That is not a break; the exponent is unchanged.

## 3. Why it is infeasible — the scary numbers

Best known classical attack is Pollard's rho, about `√n` group operations.

| Curve | Work (operations) | One fast machine (10⁹ ops/s) | Entire planet (10²⁷ ops/s) |
|---|---|---|---|
| secp256k1 | ~2¹²⁸ ≈ 10³⁸ | ~10²² years | ~10⁴ years |
| qsecp1024k1 | ~2⁵¹² ≈ 10¹⁵⁴ | ~10¹³⁷ years | ~10¹¹⁹ years |

For scale: the universe is ~1.38×10¹⁰ years old, and there are ~10⁸⁰ atoms in the observable universe.

**Per-guess odds (random guessing):**
- secp256k1: 1 in 1.16×10⁷⁷ — about winning a 1-in-292-million lottery jackpot **9 times in a row**, or picking one pre-marked atom out of ~0.12% of all atoms in the universe.
- qsecp1024k1: 1 in 1.37×10³⁰⁸ — about **36** jackpots in a row.

Even giving a random guesser every computer on Earth (10¹⁸ guesses/s) for the entire age of the universe leaves the chance of one secp256k1 hit at about 4×10⁻⁴². The bottleneck was never speed; it is the size of the space.

## 4. Bounded search (due diligence)

A baby-step/giant-step search confirmed the key is not trivially small or just below `n`:

| Curve | Searched | Result |
|---|---|---|
| secp256k1 | `d` within `2^44` of 0 and of `n` | not found |
| qsecp1024k1 | `d` within `2^40` of 0 and of `n` | not found |

## 5. The monkey

`solver/monkey.py` drew uniformly-random scalars non-stop. In one ~6.1-hour run it made 2,687,978 guesses (averaging ~122/s) and never matched more than 5 leading hex digits of a target x-coordinate. Its log is in [`attempts.csv`](attempts.csv). Expected wait for a single secp256k1 hit at that rate: about 8.6×10⁶⁷ years, roughly 6×10⁵⁷ times the age of the universe.

## 6. What would actually work

A large, fault-tolerant **quantum** computer running Shor's algorithm solves ECDLP in polynomial time. Breaking secp256k1 is estimated to need a few thousand logical qubits and millions of physical qubits; a 1024-bit curve needs several times more. No machine anywhere near that scale exists. That gap is the entire point of the original challenge: no current LLM and no current quantum computer can execute this attack, and this analysis confirms there is no classical shortcut hiding in the parameters.

## Method & caveats

Parameters were transcribed from the published challenge image and cross-checked against an open third-party transcription (project-nakamoto). secp256k1 domain parameters are the canonical SEC2 constants. The qsecp1024k1 `Gy` was truncated in the source image and reconstructed by lifting `Gx` (verified on curve, `n·G = O`); the sign choice only maps `d ↔ n−d`. "Years" figures are order-of-magnitude. Primality is established to overwhelming (probabilistic) confidence via Miller-Rabin plus bounded trial division / Pollard-rho / ECM, not full factorization.
