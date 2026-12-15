# RSAM

**Antipodal residue steering for rounded public-key encryption**  
Mahdi Hazrati · Research draft 0.2 · 14 December 2026

[![RSAM. Two opposite residues on the project dial.](docs/rsam-social.png)](docs/RSAM-v0.2.pdf)

[Read the paper](paper/RSAM-v0.2.pdf) · [Key generator](https://mahdi.is-a.dev/RSAM/#lab) · [Browser benchmark](https://mahdi.is-a.dev/RSAM/#benchmark) · [راهنمای فارسی](START-HERE-FA.md) · [LaTeX source](paper/RSAM-v0.2.tex) · [Benchmark data](results/summary.csv) · [BibTeX](docs/RSAM.bib) · [Reproduction guide](REPRODUCING.md)

Can an encryptor inspect the bits it is about to discard, reduce rounding error and still prove that different messages look alike? RSAM examines this question for public-key encryption over powers of two. It uses unstructured learning with errors (LWE) and a binary choice of representatives.

> [!WARNING]
> Research prototype for synthetic inputs only. The scheme is malleable. It has no chosen-ciphertext security, authentication or independently established security level. The implementation uses variable-time arithmetic. Never use it to protect private data.

## Try the lab in a browser

Extract the whole ZIP and open [docs/index.html](docs/index.html). Choose **Open live lab**. The browser demo runs locally with no build step. The hosted links above target the intended Pages site.

1. Select **Generate keys**. The lab creates a fresh experimental key pair and checks one random message. The default profile is screened greedy steering at dimension 128.
2. Enter `5253414d`, the four bytes of RSAM, and choose **Encrypt & decrypt**. Inspect the recovered hex and the packed ciphertext. The public file and an explicitly revealed demo private file can be checked in Python.
3. Switch to **Benchmark** and choose **Run benchmark**. The default comparison checks 5,760 messages across three selectors. Download the raw CSV or JSON for analysis.

For message sizes, binary formats, timing definitions and the Python export verifier, read the [browser lab guide](BROWSER-LAB.md). Keys and benchmark inputs stay in the browser. Downloaded private files are unencrypted. Use disposable test data.

## Start here

| If you want to… | Open |
| --- | --- |
| Inspect the JavaScript implementation | [Arithmetic](docs/rsam-core.js) · [Timing worker](docs/rsam-worker.js) · [UI](docs/lab.js) |
| Cross-check the browser, Python and paper | [Cross-language checks](tools/check_browser.py) · [Browser tests](tests/browser_smoke.py) |
| Review the mathematical construction and notation | [Paper, pages 3–5](paper/RSAM-v0.2.pdf#page=3) |
| Check the conditional IND-CPA argument | [Pages 6–7](paper/RSAM-v0.2.pdf#page=6) |
| Inspect key screening and finite optimization | [Pages 8–9](paper/RSAM-v0.2.pdf#page=8) |
| Check the observations, limitations and references | [Pages 10–13](paper/RSAM-v0.2.pdf#page=10) |
| Run a local, self-contained example | [Python reference](lab/rsam.py) |
| Inspect the measured native arithmetic | [C++17 kernel](lab/kernel.cpp) |
| Review the published parameters and all 18 combinations | [Summary CSV](results/summary.csv) |
| Set up GitHub Pages | [Publication guide](PUBLISHING.md) |

## The half-period rule

For rounding step $b$ and centered residue $[z]_b$, the two distances satisfy

$$
\left|[z]_b\right|+\left|[z+b/2]_b\right|=b/2.
$$

With a period of eight, residues 1 and 5 have distances 1 and 3 from their nearest multiples of eight. Their mean distance is 2. A single binary choice can affect many residues at once. The greedy rule charges each term when its last affecting bit is fixed. With coverage, this bounds the aggregate control and residue cost by $(s+d)b/4$. The exact rule uses a Walsh–Hadamard transform.

The selector is restricted to coins and the low matrix. In the uniform-key experiment, the independent high matrix then permits an exact shift identity. The security argument depends on a specific decisional LWE instance. Theorems 5 and 6 give the identity and the resulting chosen-plaintext bound.

### One-byte example

In the example on page 5, $q=32$, $b=4$, $Q=8$ and the inputs are $a=x=1$. The two choices cost 5 and 3. The lower-cost one produces coordinates $(5,7)$ for message bit 1. Packing them in low-bit-first order gives $5+8\cdot7=61$, the byte `0x3d`. All twelve message and coin combinations appear in [checks.json](results/checks.json).

## Reproduce the results

Use a fresh Python 3.12 environment. The replay needs only NumPy. Keep assertions enabled.

```sh
python -m venv .venv
. .venv/bin/activate
python -m pip install -r requirements.txt
python lab/rsam.py
python check.py
python tools/check_site.py
```

PowerShell users can invoke `.\.venv\Scripts\python.exe` directly. The [full guide](REPRODUCING.md) includes Windows commands, native benchmarks, exact distribution tests and paper compilation. The reproduction checks compare the recorded experiment with a separate NumPy calculation that shares the original samplers. They also verify that numerical table entries agree with the reported data.

With Node 22 or later installed, run `python tools/check_browser.py` to compare 72 JavaScript test cases against NumPy, including all 18 browser profiles. The [browser checks](BROWSER-LAB.md#check-the-implementation) also verify the exported keys and benchmark reports in Chromium. The [CI workflow](.github/workflows/verify.yml) runs both suites on pushes and pull requests.

The research manifest `SHA256SUMS` covers the original reproducibility files with their guide stored as `REPRODUCING.md`. The [smaller research ZIP](docs/RSAM-v0.2-Research.zip) is the original self-contained manuscript and replay bundle. This repository also contains the website, generator, browser benchmarks, integration tests and deployment instructions.

## What was measured

The following rows compare screened designs at equal ciphertext widths. Byte counts assume packed objects. Times are medians in microseconds per encryption and decryption pair.

| Dimension | Plain key | Steered key | Key reduction | Ciphertext | Plain µs | Greedy µs | Walsh µs |
| ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| 128 | 73,728 | 61,952 | 15.97% | 144 | 2.054 | 2.255 | 4.849 |
| 256 | 328,704 | 288,256 | 12.31% | 320 | 7.705 | 7.304 | 12.743 |
| 512 | 1,768,448 | 1,540,096 | 12.91% | 704 | 41.858 | 43.331 | 54.101 |

At dimension 512, steering saved 228,352 public-key bytes and increased the median time per pair by 3.5%. At dimension 256 the greedy path was faster. Differences in sample count and reduction loss preclude an equal-security comparison.

- Five keys per design and dimension, 30 discarded warm-ups and 200 measured trials per key and selector. Greedy and Walsh share keys and inputs.
- Both studies together cover 18,000 measured pairs across 60 generated keys. All pairs decoded correctly. A separate computation matched all 90 batches of ciphertext digests.
- The C++ timing study used one logical CPU on an AMD EPYC 7763. Packing and unpacking are included. Key generation, randomness, preprocessing and caller overhead are excluded.

[Uniform study](results/bench.json) · [Screened study](results/screen.json) · [Audit](results/audit.json) · [Deterministic vectors](results/vectors.json)

## Scope and open questions

The 128-bit statistical target bounds one term in the proof. Concrete classical and quantum security remain open. There is a direct public modification that predictably changes the plaintext. No key encapsulation, signature or RSA migration protocol is supplied. RSAM retains a project name from an earlier migration experiment. M stands for Mahdi.

Useful review targets include the joint key law, the shift identity, screening under the conditioned distribution, tighter plain baselines and the exact hardness of the stated LWE parameters. Please see [CONTRIBUTING.md](CONTRIBUTING.md) and [SECURITY.md](SECURITY.md).

## Cite the research draft

Mahdi Hazrati. *RSAM: Antipodal residue steering for rounded public-key encryption*. Research draft 0.2, 14 December 2026.

[GitHub citation metadata](CITATION.cff) · [BibTeX](docs/RSAM.bib) · [RIS](docs/RSAM.ris)

Mahdi Hazrati set the project goal and name. OpenAI ChatGPT assisted with research, construction design, derivations, code, experiments and writing. The proposed byline, claims and novelty await review. No journal acceptance, peer review or security certification is claimed.

## Website and reuse

The site in [docs](docs/) is static and needs no build or tracking service. Preview it with `python -m http.server 8000 --bind 127.0.0.1 --directory docs`. For full subpath and metadata checks, run `python tools/check_site.py`. See the [publishing instructions](PUBLISHING.md) for the intended address and the fallback if the main domain is served separately.

The bundled DM Sans, DM Mono and Space Grotesk fonts include their SIL Open Font License texts in [docs/fonts](docs/fonts/). No general software or manuscript license has been assigned in this package. Please obtain the author's permission before reuse outside applicable rights.
