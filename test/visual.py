"""Layout check against MOCKED RPC responses. Not a Studionet test."""
import json, subprocess, time, os
from playwright.sync_api import sync_playwright
fx = json.loads(subprocess.check_output(['node', 'test/fixtures.mjs']))
schema = json.load(open('docs/contract_schema.json'))
srv = subprocess.Popen(['node_modules/.bin/vite', 'preview', '--port', '4173', '--strictPort'], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
time.sleep(3); os.makedirs('artifacts/screenshots', exist_ok=True); bad = []
def rpc(route):
    q = route.request.post_data_json; m = q['method']; res = None
    if m == 'eth_chainId': res = '0xf22f'
    elif m == 'gen_getContractSchema': res = schema
    elif m == 'gen_call':
        d = q['params'][0]['data']; has = lambda s: s.encode().hex() in d
        for name in ['list_claims_by_claimant', 'get_catalog', 'get_limits', 'get_credential']:
            if has(name): res = fx[name]; break
        else:
            # claim id is the last calldata argument: small int n is encoded as byte (n<<3|1)
            res = fx['claim:2' if '11' in d[-12:] else 'claim:1']
    else: bad.append('unmocked ' + m)
    route.fulfill(json={'jsonrpc': '2.0', 'id': q['id'], 'result': res})
try:
    with sync_playwright() as p:
        b = p.chromium.launch()
        for w, h in [(375, 812), (390, 844), (768, 1024), (1440, 900), (1920, 1080)]:
            pg = b.new_page(viewport={'width': w, 'height': h})
            pg.on('console', lambda m: m.type == 'error' and bad.append(m.text))
            pg.on('pageerror', lambda e: bad.append(str(e)))
            pg.route('https://studio.genlayer.com/api', rpc)
            for name, frag in [('home', ''), ('explore', 'explore'), ('form', 'new/OPEN_SOURCE_CONTRIBUTOR'), ('passport', 'passport/0x' + '1'*40), ('claim', 'claim/1'), ('pending', 'claim/2')]:
                pg.goto('http://localhost:4173/#' + frag); pg.wait_for_selector('main h1'); pg.wait_for_timeout(1200)
                pg.screenshot(path=f'artifacts/screenshots/{name}-{w}.png', full_page=True)
                if name == 'form':
                    pg.fill('[name=handle]', 'mock-handle'); pg.click('text=Continue')
                    pg.fill('[name=primary]', 'https://github.com/other/project/pull/1'); pg.click('text=Continue')
                    pg.wait_for_selector('text=Check what you will sign', timeout=3000)
                    pg.screenshot(path=f'artifacts/screenshots/review-{w}.png', full_page=True)
                if 'undefined' in pg.inner_text('main'): bad.append(f'{name} {w}: shows undefined')
                over = pg.evaluate('document.documentElement.scrollWidth - innerWidth')
                if over > 0: bad.append(f'{name} {w}: overflow {over}px')
        b.close()
finally: srv.terminate()
print('PROBLEMS:', sorted(set(bad)) or 'none')
from PIL import Image
def sheet(w, out):
    ims = [Image.open(f'artifacts/screenshots/{n}-{w}.png') for n in ['home', 'explore', 'form', 'passport', 'claim', 'pending']]
    s = Image.new('RGB', (sum(i.width for i in ims) + 60, max(i.height for i in ims)), 'red'); x = 0
    for i in ims: s.paste(i, (x, 0)); x += i.width + 20
    s.thumbnail((1800, 1800)); s.save(out)
sheet(375, '/tmp/m.png'); sheet(1440, '/tmp/d.png')
