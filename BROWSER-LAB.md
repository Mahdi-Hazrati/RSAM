# RSAM browser lab

The lab implements the 18 combinations in the 0.2 manuscript. The default experiment uses a screened key, dimension 128 and greedy steering. Every generated pair is checked against a new random message before the page displays it. The lab accepts synthetic fixed-width messages only. The construction is malleable, variable-time and unreviewed for practical security.

## Run locally

Extract the entire project. Open [docs/index.html](docs/index.html) in a recent browser and choose **Open live lab**. The website ships with scripts, fonts, styles, data and figures. It has no application server, analytics, remote fonts or package installation step. For browsers that block local file workers, run this from the repository root and visit [the local lab](http://127.0.0.1:8000/#lab).

```sh
python -m http.server 8000 --bind 127.0.0.1 --directory docs
```

The links to the author and GitHub require internet access. Once published, `#lab` opens the key generator and `#benchmark` opens the timing panel. A host enforcing a Content Security Policy must allow the lab's local scripts and styles and its blob workers. Test the final page on the intended domain.

## Generate and inspect a pair

1. Choose a dimension, certificate and selector. The byte counts update before any key is generated.
2. Select **Generate keys**. Inspect the error bound, matrix row count and control count. The public identifier shows SHA-256 if the browser provides the digest API. Otherwise the label identifies a 32-byte prefix.
3. Enter a test string from the table or use **Random**. Choose **Encrypt & decrypt**. The recovered hex string must equal the input. Editing the input clears the previous result. Running the same message again samples fresh coins.
4. Open **Packed ciphertext** to inspect or save the ciphertext. **Public .bin** downloads the public matrix data. **Reveal** briefly shows the first 32 private bytes and enables an unencrypted private file download. Select **Hide** to mask it again.
5. Choose **Clear** to terminate the key worker. Changing dimensions, study or selector also drops the pair. Switching to Benchmark hides the private preview. A benchmark uses an independent worker. Changes to its dimension, study or selector also change the generator profile.

| Dimension | Message bits | Example hex | Private file | Screened greedy public file | Screened ciphertext |
| ---: | ---: | --- | ---: | ---: | ---: |
| 128 | 32 | `5253414d` | 4,096 B | 61,952 B | 144 B |
| 256 | 64 | `5253414d5253414d` | 16,384 B | 288,256 B | 320 B |
| 512 | 128 | `000102030405060708090a0b0c0d0e0f` | 65,536 B | 1,540,096 B | 704 B |

The dimensions are matrix sizes. A successful round trip checks correctness for that input. It establishes no security level. The lab uses `crypto.getRandomValues` for fresh random bytes and rejects out-of-range samples to avoid modulo bias. It does not send keys or inputs to a server or write them to web storage. Browser memory, extensions and explicit downloads may retain data. Clearing a pair does not erase downloaded files or guarantee memory erasure.

## Read the binary files in Python

All three files must come from the same generated pair and profile. Save the private file only for a disposable experiment. Download a fresh ciphertext after setting the desired message. The filenames use the pattern `RSAM-0.2-{study}-{d}-{selector}-{object}.bin`. Use the actual downloaded filenames if the browser added a suffix. From the project root, after installing the research requirements, run the default example below.

```sh
python tools/verify_export.py --expected 5253414d RSAM-0.2-screened-128-greedy-public.bin RSAM-0.2-screened-128-greedy-private-demo.bin RSAM-0.2-screened-128-greedy-ciphertext.bin
```

Use `--dimension 256` or `--dimension 512`, `--study uniform` or `--selector plain` / `--selector walsh` as appropriate. The script checks matrix dimensions, coefficient support, the binary inverse, coverage, the error certificate and the expected decoded bytes. It also prints the public key digest. These are consistency checks. The scheme has no authenticated ciphertext format.

- The public file is row-major `W` with unsigned 16-bit little-endian coefficients, followed by row-major `M` packed as bits with the low bit first. For `m` public rows, dimension `d` and `ℓ = d/4` message bits, the total is `2md + ℓd/8` bytes.
- The private file is the row-major `d × ℓ` matrix `D`, one signed two's-complement byte per coefficient. This convenient demo encoding uses more bytes than a compressed ternary or small-integer representation.
- Each ciphertext has `d` consecutive `k`-bit coefficients packed least-significant bit first. The profile supplies `k`. Message bits within each byte use the same order. No headers, flags or checksums are embedded.
- The score is the sum of absolute selected coefficients and absolute centered rounding residues. The flag string lists control bits starting with control 0. Keeping those bits out of the ciphertext is part of the construction.

## Interpret the benchmark

Select **Benchmark**, choose a run length, then **Run benchmark**. **Compare all selectors** runs plain rounding, greedy steering and exact Walsh. Uncheck it to time a single selector. **Stop** terminates the worker and discards the incomplete run. Other browser tabs, power saving, JIT compilation and garbage collection can affect observations. Keep the tab visible and compare several runs under similar conditions.

| Dimension | Pairs per batch | Quick · 5 batches | Standard · 12 | Extended · 24 |
| ---: | ---: | ---: | ---: | ---: |
| 128 | 128 | 1,920 | 4,608 | 9,216 |
| 256 | 48 | 720 | 1,728 | 3,456 |
| 512 | 16 | 240 | 576 | 1,152 |

Counts in the last three columns are **per selector** across three keys. Comparing all selectors triples them. In the default run the total is `3 selectors × 3 keys × 5 batches × 128 = 5,760`. A warm-up batch for each key and selector is checked and discarded.

- **Key generation** uses the worker clock from sampling through preparation of masks and checks. It excludes worker startup, export serialization, fingerprinting and the initial test round. The generator shows one observation. The benchmark reports the median of three.
- **Encryption and decryption** are timed individually in two loops per batch. Input messages and coins are ready before timing. Packing, unpacking and the score check are included. Every result is verified afterward. A mismatch stops the run and suppresses timing exports.
- **Pair times** use total batch duration divided by the batch size. The median and p95 use the sorted batch means at one-based rank `ceil(p × number of batches)`. A p95 of batch means cannot predict the p95 latency of individual operations. Throughput divides one million by the arithmetic mean pair time in microseconds. A zero reading indicates limited timer resolution.
- **Fair comparisons** share keys and input batches between greedy and Walsh, alternating order. Plain rounding has its own plans and keys. Key generation times for greedy and Walsh repeat the same observations when compared. Sample counts and mathematical bounds differ across plans.
- **Exports** include settings, counts and batch times. JSON also includes summaries and per-key times. CSV repeats each key time in every corresponding batch row. Count each key index once for a key-generation summary of one selector. Neither export contains test messages, coins, keys or ciphertexts.

The [native measurements](results/summary.csv) in the paper have their own harness, hardware, sample design and timing boundaries. Browser timings measure the current JavaScript implementation on the current device. Neither experiment estimates resistance to cryptanalysis.

## Check the implementation

The numerical implementation lives in [rsam-core.js](docs/rsam-core.js). The [worker](docs/rsam-worker.js) owns the experimental key and the timing loops. [lab.js](docs/lab.js) handles forms, reporting and downloads. The project includes an independent NumPy replay of 72 ciphertexts across all 18 combinations, plus end-to-end testing in a real browser. These checks require Python 3.12 with the research requirements, Node 22 or later, and Playwright for the last test.

```sh
python -m pip install -r requirements.txt
python tools/check_site.py
python tools/check_browser.py
python -m pip install playwright
python -m playwright install chromium
python tests/browser_smoke.py
```

Set `CHROMIUM_PATH` to use an existing compatible Chromium executable. The last test opens the extracted HTML as a file, then starts a temporary loopback server under `/RSAM/`. It checks generated files against NumPy, both report formats, form errors, cancellation, key clearing, local requests and small screens. Temporary keys are discarded. The optional [artwork script](tools/render_orbit.py) requires Pillow and SciPy in addition to NumPy. Its surface is decorative. The numbered ring and antipodal points illustrate the period-eight example.

