"""Reproduce the deterministic RSAM release checks without rewriting data."""
import csv,hashlib,io,json,os,subprocess,sys
from pathlib import Path
root=Path(__file__).parent.resolve()
if not __debug__:raise RuntimeError('Assertions required')
for line in (root/'SHA256SUMS').read_text(encoding='ascii').splitlines():
    digest,name=line.split('  ',1)
    if hashlib.sha256((root/name).read_bytes()).hexdigest()!=digest:
        raise ValueError(f'File changed relative to the release: {name}')
print('Manifest verified',flush=True)
for command,expected in [('records','summary.csv'),('verify','checks.json'),
                         ('vectors','vectors.json'),('audit','audit.json')]:
    raw=subprocess.check_output([sys.executable,str(root/'lab'/(command+'.py'))],
                         cwd=root,env={**os.environ,'PYTHONDONTWRITEBYTECODE':'1'})
    actual=raw.decode('utf-8')
    wanted=(root/'results'/expected).read_text(encoding='utf-8')
    if expected.endswith('csv'):
        def parse(t):return list(csv.reader(io.StringIO(t)))
    else:parse=json.loads
    assert parse(actual)==parse(wanted),expected
    print(command+' matched '+expected,flush=True)
print('All deterministic checks passed. This does not certify security.')
