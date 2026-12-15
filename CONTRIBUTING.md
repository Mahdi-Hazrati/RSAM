# Reviewing RSAM

Start with the exact draft version, section and equation that your report concerns. Separate algebraic claims, empirical observations and assumptions. For mathematical feedback, give the smallest example or a complete derivation. For changes to the selector, state which public bits it inspects and how the representative distribution changes.

For a reproducibility issue include the OS, compiler and flags, Python and NumPy versions, parameters, public seed, expected output and observed output. Use only synthetic data. Keep additional timing runs under `rerun/`. Do not silently replace the recorded observations.

The reference package is versioned. Verify it with `python check.py`. Check web changes with `python tools/check_site.py`, then test the residue dial and benchmark selector with the keyboard on small and large screens. Keep the manuscript, site and numerical tables consistent.

Please discuss major changes in an issue before submitting a patch. Read [SECURITY.md](SECURITY.md) before posting material that could expose private information.
