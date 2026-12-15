"""Exercise browser UI offline and under a project prefix. Requires Python Playwright."""
import csv
import hashlib
import io
import json
import os
import shutil
import sys
import tempfile
import threading
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from playwright.sync_api import sync_playwright, expect

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'tools'))
from verify_export import verify


class LocalFiles(SimpleHTTPRequestHandler):
    def log_message(self, *args):
        pass


def saved(page, button, suffix):
    with page.expect_download() as job:
        page.click(button)
    item = job.value
    assert item.suggested_filename.endswith(suffix)
    data = item.path().read_bytes()
    item.delete()
    return data


def fits(page, width):
    page.set_viewport_size({'width':width, 'height':900})
    assert page.evaluate('document.documentElement.scrollWidth <= innerWidth'), width
    overflow = page.evaluate("""() => [...document.querySelectorAll(
        '.hero .actions, .desk, .modes, .labTitle, .keyHead, .estimates, #parameters, .exportRow, .inputBar, .speed'
    )].filter(el=>el.offsetWidth && el.scrollWidth>el.clientWidth+2).map(el=>el.className || el.id)""")
    assert not overflow, (width, overflow)


def generate(page, d, study, selector, text):
    page.click(f'[data-size="{d}"]')
    page.select_option('#study', study)
    page.select_option('#selector', selector)
    page.click('#generate')
    expect(page.locator('#keyOutput')).to_be_visible(timeout=20000)
    expect(page.locator('#match')).to_contain_text('Verified')
    page.fill('#msg', 'zz')
    page.click('#roundTrip')
    expect(page.locator('#msgError')).to_contain_text('hex digits')
    expect(page.locator('#trialResult')).to_be_hidden()
    page.fill('#msg', text)
    page.click('#roundTrip')
    expect(page.locator('#recovered')).to_have_text(text.lower())
    expect(page.locator('#match')).to_contain_text('Verified')
    public = saved(page, '#publicDownload', '-public.bin')
    fingerprint = page.inner_text('#fingerprint')
    if 'SHA-256' in page.inner_text('#fingerLabel'):
        assert hashlib.sha256(public).hexdigest() == fingerprint
    else:
        assert public[:32].hex() == fingerprint
    expect(page.locator('#privateDownload')).to_be_hidden()
    page.click('#reveal')
    expect(page.locator('#privateDownload')).to_be_visible()
    preview = page.inner_text('#secret')
    private = saved(page, '#privateDownload', '-private-demo.bin')
    assert private[:32].hex() == preview
    expect(page.locator('#privateDownload')).to_be_hidden()
    page.click('#cipherSummary')
    wire = saved(page, '#wireDownload', '-ciphertext.bin')
    assert wire.hex() == page.text_content('#ciphertext')
    value, bound = verify(d, study, selector, public, private, wire, text)
    assert f'{bound:,}' in page.inner_text('#certificate') and value == text.lower()
    print('Browser exports verified with NumPy', d, study, selector, len(public), len(private), len(wire))
    return fingerprint


def measure(page, count, selectors):
    page.click('#runBench')
    expect(page.locator('#benchOutput')).to_be_visible(timeout=90000)
    assert f'{count:,} pairs verified' in page.inner_text('#benchMessage')
    report = json.loads(saved(page, '#json', '.json'))
    table = list(csv.DictReader(io.StringIO(saved(page, '#csv', '.csv').decode())))
    assert report['failed'] == 0 and report['verified'] == count
    assert sum(int(x['verified']) for x in table) == count
    assert [row['selector'] for row in report['rows']] == selectors
    assert len(table) == sum(len(row['samples']) for row in report['rows'])
    assert not {'privateKey','publicKey','msg','coins','wire','secret','fingerprint'} & set(table[0])
    for row in report['rows']:
        assert len(row['keygenMs']) == 3 and row['verified'] == count//len(selectors)
        assert set(row) == {'selector','pkBytes','ctBytes','skBytes','k','controls','free','keygenMs',
                            'samples','verified','timing','pairsPerSecond'}
        assert row['timing']['pairUs']['median'] <= row['timing']['pairUs']['p95']
        for sample in row['samples']:
            assert set(sample) == {'key','batch','encryptUs','decryptUs','pairUs'}
            assert abs(sample['encryptUs'] + sample['decryptUs'] - sample['pairUs']) < 1e-6
    print('Benchmark exports checked', count, 'pairs across', len(table), 'batches')


def run(browser, url, offline):
    page = browser.new_page(viewport={'width':1366,'height':900}, accept_downloads=True,
                            reduced_motion='reduce')
    page.set_default_timeout(12000)
    errors, requests = [], []
    page.on('pageerror', lambda e: errors.append(str(e)))
    page.on('requestfailed', lambda req: errors.append(req.url))
    page.on('request', lambda req: requests.append(req.url))
    page.goto(url if offline else url+'#benchmark')
    page.evaluate('document.fonts.ready')
    if offline:
        page.click('[data-shift="1"]')
        assert page.input_value('#residue') == '2'
        page.click('[data-d="256"]')
        assert 'less time' in page.inner_text('#compare')
        page.click('.hero a[href="#lab"]')
        key = generate(page, 128, 'screened', 'greedy', '5253414D')
        for width in (320,360,390,768,820,1024,1440):
            fits(page, width)
        page.click('#reveal')
        page.click('#benchTab')
        measure(page, 5760, ['plain','greedy','walsh'])
        for width in (320,375,500,820,1366):
            fits(page, width)
        page.click('#keysTab')
        assert page.inner_text('#fingerprint') == key
        expect(page.locator('#secretTools')).to_be_hidden()
        page.click('#clear')
        expect(page.locator('#keyOutput')).to_be_hidden()
        assert page.text_content('#fingerprint') == ''
    else:
        expect(page.locator('#benchPanel')).to_be_visible()
        page.click('[data-size="512"]')
        page.select_option('#runs','24')
        page.click('#runBench')
        page.click('#stop')
        expect(page.locator('#benchMessage')).to_contain_text('Stopped')
        expect(page.locator('#benchOutput')).to_be_hidden()
        page.uncheck('#allModes')
        page.select_option('#runs','5')
        page.select_option('#study','uniform')
        page.select_option('#selector','walsh')
        measure(page, 240, ['walsh'])
        fits(page, 390)
        page.click('#menuButton')
        page.click('nav .liveLink')
        expect(page.locator('#keysPanel')).to_be_visible()
        generate(page, 512, 'uniform', 'walsh', '0123456789abcdef'*2)
        fits(page, 320)
        page.click('[data-size="256"]')
        expect(page.locator('#keyOutput')).to_be_hidden()
        generate(page, 256, 'screened', 'plain', '5253414d'*2)
    assert not errors, errors
    assert all(r.startswith(('blob:','data:','file:' if offline else url)) for r in requests), requests
    page.close()
    print('PASS', 'file' if offline else '/RSAM/')


def main():
    with tempfile.TemporaryDirectory() as temp, sync_playwright() as pw:
        shutil.copytree(ROOT/'docs', Path(temp)/'RSAM')
        handler = partial(LocalFiles, directory=temp)
        browser = pw.chromium.launch(executable_path=os.getenv('CHROMIUM_PATH'), headless=True)
        try:
            run(browser, (ROOT/'docs/index.html').as_uri(), True)
            with ThreadingHTTPServer(('127.0.0.1', 0), handler) as server:
                thread = threading.Thread(target=server.serve_forever, daemon=True)
                thread.start()
                try:
                    run(browser, f'http://127.0.0.1:{server.server_port}/RSAM/', False)
                finally:
                    server.shutdown()
                    thread.join()
        finally:
            browser.close()


if __name__ == '__main__':
    main()

