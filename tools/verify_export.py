"""Read the three raw files from one RSAM browser experiment. Synthetic inputs only."""
from argparse import ArgumentParser
from pathlib import Path
import hashlib
import sys
import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'lab'))
from rsam import choose, center, decrypt, unpack
from screen import cert, screened_plan


def verify(d, study, selector, public, secret, wire, expected=None):
    """Check matrix relations, the declared bound and recovery of a test message."""
    if d not in (128, 256, 512) or study not in ('screened', 'uniform') or selector not in ('plain', 'greedy', 'walsh'):
        raise ValueError('Unknown profile')
    p = (screened_plan if study == 'screened' else choose)(d, selector != 'plain')
    if (len(public), len(secret), len(wire)) != (p.pkbytes, p.d*p.ell, p.nbytes):
        raise ValueError('Wrong export sizes. Check the profile and file order.')
    n = p.d*p.m
    W = np.frombuffer(public, '<u2', n).reshape(p.m, p.d).astype('int64')
    M = np.unpackbits(np.frombuffer(public[2*n:], 'uint8'), bitorder='little').reshape(p.ell, p.d).astype('int64')
    D = np.frombuffer(secret, 'int8').reshape(p.d, p.ell).astype('int64')
    if np.abs(D).max() > 2 or not np.array_equal((M@D) % 2, np.eye(p.ell)):
        raise ValueError('Private coefficients or binary inverse check failed')
    if p.s and not (W[:p.s] & 1).any(axis=0).all():
        raise ValueError('Missing control coverage')
    # Every partial sum is below d * 2 * 65536, exact even with float64 GEMM.
    E = center((W.astype('d') @ D.astype('d')).astype('int64'), p.q)
    if np.abs(E).max() > 2:
        raise ValueError('Public and private matrices are inconsistent')
    limit = cert(p, D, E) if study == 'screened' else 2*p.score_bound
    if limit >= p.q//4:
        raise ValueError('Error bound failed')
    recovered = np.packbits(decrypt(p, D, unpack(wire, p)).astype('uint8'), bitorder='little').tobytes()
    if expected is not None and bytes.fromhex(expected) != recovered:
        raise ValueError('Decoded message differs from the expected test message')
    return recovered.hex(), int(limit)


def main():
    parser = ArgumentParser(description=__doc__)
    parser.add_argument('--dimension', choices=[128, 256, 512], type=int, default=128)
    parser.add_argument('--study', choices=['screened', 'uniform'], default='screened')
    parser.add_argument('--selector', choices=['plain', 'greedy', 'walsh'], default='greedy')
    parser.add_argument('--expected', required=True, help='Expected synthetic message in hex')
    for field in ('public', 'private', 'ciphertext'):
        parser.add_argument(field, type=Path)
    args = parser.parse_args()
    try:
        blobs = []
        for path in (args.public, args.private, args.ciphertext):
            if path.stat().st_size > 5_000_000:
                raise ValueError('Input exceeds the largest demo profile')
            blobs.append(path.read_bytes())
        msg, limit = verify(args.dimension, args.study, args.selector, *blobs, expected=args.expected)
    except (OSError, ValueError) as err:
        parser.error(str(err))
    print('Public SHA-256', hashlib.sha256(blobs[0]).hexdigest())
    print('Error bound', limit, '< 16384')
    print('Recovered', msg)
    print('PASS | synthetic round trip only | the ciphertext has no authentication')


if __name__ == '__main__':
    main()

