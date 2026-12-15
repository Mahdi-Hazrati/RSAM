"""Generate machine-readable results and compare manuscript table entries."""
from decimal import Decimal, ROUND_HALF_UP
import csv, io, json, math, sys
from pathlib import Path
from rsam import choose
from screen import screened_plan

def two(x):
    return str(Decimal(str(x)).quantize(Decimal("0.01"),rounding=ROUND_HALF_UP))

def manuscript_rows(src):
    # These are data rows only. Allow LaTeX spacing commands within fields.
    out=[]
    for line in src.splitlines():
        if '&' not in line or not line.endswith('\\\\'):continue
        row=[a.replace('\\,','').replace('\\%','').replace('$','').strip() for a in line[:-2].split('&')]
        out.append(row)
    return out

def report(root):
    paper=(Path(__file__).resolve().parents[1]/'paper/RSAM-v0.2.tex').read_text(encoding='utf-8')
    tables=manuscript_rows(paper)
    studies=[json.loads((root/(file+'.json')).read_text())['data'] for file in ('bench','screen')]
    buf=io.StringIO()
    writer=csv.writer(buf,lineterminator='\n')
    writer.writerow(['study','selector','d','n','message_bits','q','k','s','f','radius','extra','m','LWE_samples',
                     'pk_bytes','ct_bytes','statistical_margin','log2_rejection_bound','tilt','max_C',
                     'enc_median_us','dec_median_us','pair_median_us','pair_p95_us','mean_score','max_score','count'])
    for d in (128,256,512):
        screen=[]
        for i,mode in enumerate(('plain','greedy','walsh')):
            timing=[str(d) if i==0 else '',mode.title()]
            for study,log in enumerate(studies):
                st=mode!='plain'
                p=screened_plan(d,st) if study else choose(d,st)
                entry=log[f'{d}-{mode}']; s=entry['summary']
                max_c=max(k['certificate'] for k in entry['keys']) if study else ''
                bound=entry.get('log2_rejection_bound','')
                row=[('Steered' if st else 'Plain'),p.d,p.k,p.s,p.f,p.radius,p.extra,p.m,p.pkbytes,p.nbytes,two(p.mask_gap_bits)]
                assert list(map(str,row)) in tables,row
                timing += [two(s['enc_us'][0]),two(s['dec_us'][0]),' / '.join(map(two,s['total_us']))]
                if study and i<2:screen.append([entry['tilt'],two(bound),max_c,p.pkbytes])
                writer.writerow(['screened' if study else 'uniform',mode,d,p.d-p.ell,p.ell,p.q,p.k,p.s,p.f,p.radius,
                                 p.extra,p.m,p.d+p.m,p.pkbytes,p.nbytes,round(p.mask_gap_bits,8),bound,entry.get('tilt',''),
                                 max_c,s['enc_us'][0],s['dec_us'][0],*s['total_us'],s['avg_score'],s['max_score'],s['count']])
            assert timing in tables,timing
        row=[str(d)]+[',\\ '.join(str(item[j]) for item in screen) for j in range(3)]
        row.append(two(100*(1-screen[1][3]/screen[0][3])))
        assert row in tables,row
    return buf.getvalue()

if __name__=='__main__':
    if not __debug__:raise RuntimeError('Assertions required')
    root=Path(__file__).resolve().parents[1]/'results'
    sys.stdout.write(report(root))
