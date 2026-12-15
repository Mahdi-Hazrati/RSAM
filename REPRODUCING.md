# RSAM 0.2

**Antipodal residue steering for rounded public-key encryption**

Research manuscript and reproducibility package, 14 December 2026. Project lead and proposed byline — Mahdi Hazrati. M stands for Mahdi. The PDF contains an author-review and AI assistance disclosure.

**Research only.** Use synthetic inputs. The encryption primitive is malleable, has no integrity or chosen-ciphertext security, and uses unevaluated parameters. The implementation is variable-time. A 128-bit statistical margin does not establish 128-bit computational security. No RSA keys, RSA formats or hybrid cryptosystem are used. The earlier RSAM 0.1 migration experiment is separate.

## Where to start

- Read [the manuscript](paper/RSAM-v0.2.pdf) for the construction on page 3, a one-byte example on page 5, the two-part reduction on pages 6–7, and limitations on page 12.
- Inspect [summary.csv](results/summary.csv) to compare the 18 combinations of design, size and selector. The unit of timing is a microsecond.
- Run the commands below to check the original measurements and regenerate the deterministic examples. Use a fresh directory for new timing logs.
- The publication source is [RSAM-v0.2.tex](paper/RSAM-v0.2.tex). The file includes the bibliography. No separate database or image assets are needed.

## Reproduce the results

The measured environment used Python 3.12.16, NumPy 2.3.5, GNU C++ 14.2.0 and Linux x86-64 on an AMD EPYC 7763. The audit and examples need Python and NumPy only. Keep assertions enabled. Use a 64-bit machine. The scripts use the supplied finite parameters and make no promise for arbitrarily large ones.

### Reference and replay

From this directory on Linux or WSL, set up a local environment if needed.

```sh
python3 -m venv .venv
. .venv/bin/activate
python -m pip install -r requirements.txt
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1
python lab/rsam.py
python check.py
```

On Windows, the same Python checks can run in PowerShell.

```powershell
py -3.12 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
$env:OPENBLAS_NUM_THREADS = "1"
$env:OMP_NUM_THREADS = "1"
.\.venv\Scripts\python.exe lab\rsam.py
.\.venv\Scripts\python.exe check.py
```

The example draws a fresh synthetic 32-bit message using the operating system. It prints a different example on each run. The deterministic checks use the public PCG64 seeds in the records. The checks verify archive hashes, compare all three numerical tables with the supplied logs and plans, verify exact toy laws, regenerate 12 examples, and replay 18,000 recorded ciphertexts in NumPy. They share the original samplers with the experiment. This is an implementation check, with no external review implied.

### New timing measurements

The native harness expects Linux, GNU C++ and a 64-bit environment. It builds a temporary shared object and removes it when finished. The supplied logs used logical CPU 1. On a host that excludes CPU 1 from the process affinity mask, select an available CPU or omit the taskset prefix. Retain the single-thread environment variables above.

```sh
mkdir -p rerun
taskset -c 1 python lab/bench.py > rerun/bench.json
taskset -c 1 python lab/run_screen.py > rerun/screen.json
python lab/verify.py rerun/bench.json
python lab/audit.py rerun
```

Only JSON goes to standard output. Progress goes to standard error. Timings depend on the machine and its load. Wire digests and integer scores should reproduce with the documented inputs. The median of each trial's combined encryption and decryption time is computed directly. Input generation, key generation, preprocessing, memory allocation for work buffers and caller overhead are excluded from those timings.

### Print from source

Use a standard TeX Live installation with pdfLaTeX, Latin Modern, AMS fonts, microtype, booktabs, geometry, xcolor, fancyhdr, titlesec, graphicx and hyperref. Run twice for references, then run again if the log requests it. No shell escape is required.

```sh
cd paper
pdflatex -interaction=nonstopmode -halt-on-error RSAM-v0.2.tex
pdflatex -interaction=nonstopmode -halt-on-error RSAM-v0.2.tex
```

The build rewrites the PDF, so work in a copy if you intend to verify the original manifest later. Print on A4 at actual size.

## Reproduction map

| File | Purpose |
| --- | --- |
| lab/rsam.py | Matrix sampling, the uniform certificate optimizer, greedy selector, codec and a synthetic round trip |
| lab/screen.py | Screened plans, exact rational bounds for twelve tilts, and restart on rejection |
| lab/kernel.cpp | Native arithmetic, greedy selector and exact Walsh transform for the measured profiles |
| lab/bench.py and lab/run_screen.py | Uniform and screened timing experiments |
| lab/verify.py | One-byte example, exact shift moment, small key distribution, Walsh enumeration and radius checks |
| lab/audit.py | Vectorized replay of all measured pairs, numerator checks and comparisons with native ciphertext digests |
| lab/vectors.py | Twelve deterministic examples with sizes, public-key digests and ciphertext bytes |
| lab/records.py | Numerical table checks and CSV export for the supplied results |
| results/bench.json and results/screen.json | Synthetic trial scores and raw measured nanoseconds, grouped by design and key |
| results/checks.json and results/audit.json | Exact test counts, the one-byte example and replay totals |
| results/vectors.json | Seeded examples spanning all sizes in Table 1 |
| SHA256SUMS | Local integrity check for released files. The manifest is unsigned. |

## Conventions and boundaries

- In the uniform study the seed is 20261214 plus d. In the screened study it is 912014 plus d. Input generation order is fixed in lab/bench.py. Each profile has 5 keys, 30 discarded warm-ups and 200 retained observations per key. The two steering modes share the same five keys and data. Benchmarks use synthetic, reproducible randomness exclusively.
- The first e free coordinates have the larger radius. A zero flag wins a greedy tie. For exact selection take the first minimizing Walsh index in increasing order with the first control in the least significant bit.
- Pack each ciphertext coordinate in k bits, with the low bit first. For the size tests only, concatenate W as row-major little-endian 16-bit integers and M as a row-major bit string, low bit first. This is a measurement convention with no algorithm negotiation, validation protocol or authentication.
- For a screened experiment use screened_key, which also enforces the secret-dependent test. The internal keygen routine by itself produces the law before that test. Treat the error matrix returned by the laboratory as private diagnostic information.
- The optional field plain_one_more_drop_fixed_coins_norm_bound records an exploratory per-key check at twice the original plain rounding step with unchanged radii. It is not the separately optimized screening study.
- The one-byte example in checks.json lists rows in the order a, x, message, flag, score, two ciphertext coordinates and hexadecimal wire byte. The exact law test at modulus four checks only the key distribution.
- No code in this package establishes computational hardness, implements a key encapsulation mechanism or digital signature, or provides a protocol for production deployment.
