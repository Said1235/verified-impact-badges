import '@fontsource/bricolage-grotesque/700.css';
import '@fontsource/atkinson-hyperlegible/400.css';
import '@fontsource/atkinson-hyperlegible/700.css';
import { createClient } from 'genlayer-js';
import { studionet } from 'genlayer-js/chains';
import { TransactionHashVariant } from 'genlayer-js/types';
import schema from '../docs/contract_schema.json';
import { run, track, plain, evidenceError, isPending, type Op } from './core';
import './style.css';
import { asClaim, title, ABOUT, STATE, explain, summary, challengeSummary } from './views';

const ADDR = (import.meta.env.VITE_CONTRACT_ADDRESS || '0xcB1fD7d43dFf211Ef144ECC9997a3A47317a443e') as `0x${string}`;
const EXPLORER = 'https://explorer-studio.genlayer.com';
const reader: any = createClient({ chain: studionet });
let provider: any, account = '', verified = false, catalog: any, limits: any;

const read = async (functionName: string, args: any[] = [], final = false) =>
  plain(await reader.readContract({ address: ADDR, functionName, args, ...(final && { transactionHashVariant: TransactionHashVariant.LATEST_FINAL }) }));

type Kid = Node | string | false | undefined;
function h(tag: string, props: any = {}, ...kids: Kid[]) {
  const el: any = Object.assign(document.createElement(tag), props);
  el.append(...kids.filter(Boolean) as (Node | string)[]);
  return el as HTMLElement;
}
const $ = (s: string) => document.querySelector(s) as HTMLElement;
const say = (m: string) => { $('#status').textContent = m; };

const ops = (): Op[] => { try { return JSON.parse(localStorage.getItem('ops:' + ADDR) || '[]'); } catch { return []; } };
const save = (o: Op) => { try { localStorage.setItem('ops:' + ADDR, JSON.stringify([o, ...ops().filter(x => x.id !== o.id)].slice(0, 30))); } catch {} };
const wait = (hash: string) => reader.waitForTransactionReceipt({ hash, waitUntil: 'decided', interval: 5000, retries: 120, fullTransaction: true });

const wallets = new Map<string, any>();
addEventListener('eip6963:announceProvider', (e: any) => { wallets.set(e.detail.info.name, e.detail.provider); restore(e.detail.info.name, e.detail.provider); queueMicrotask(render); });
dispatchEvent(new Event('eip6963:requestProvider'));

// Events from a wallet that is no longer selected are ignored.
const watched = new Set<any>();
function watch(p: any) {
  if (watched.has(p)) return; watched.add(p);
  p.on?.('accountsChanged', (a: string[]) => { if (provider === p) { account = a[0] || ''; render(); } });
  p.on?.('chainChanged', () => { if (provider === p) render(); });
  p.on?.('disconnect', () => { if (provider === p) { account = ''; render(); } });
}
const remember = (name: string) => { try { localStorage.setItem('wallet', name); } catch {} };
/** After a reload, restore only an already authorized wallet. Never prompts. */
async function restore(name: string, p: any) {
  try {
    if (account || localStorage.getItem('wallet') !== name) return;
    const [a] = await p.request({ method: 'eth_accounts' });
    if (a) { account = a; provider = p; watch(p); render(); }
  } catch {}
}

async function connect(p: any) {
  const chainId = '0x' + studionet.id.toString(16);
  [account] = await p.request({ method: 'eth_requestAccounts' });
  try { await p.request({ method: 'wallet_switchEthereumChain', params: [{ chainId }] }); }
  catch (e: any) {
    if (e.code !== 4902) throw e;
    await p.request({ method: 'wallet_addEthereumChain', params: [{ chainId, chainName: studionet.name, nativeCurrency: studionet.nativeCurrency, rpcUrls: studionet.rpcUrls.default.http, blockExplorerUrls: [EXPLORER] }] });
  }
  if (provider !== p) watch(p);
  provider = p; render();
}

async function write(fn: string, args: any[]) {
  if (!verified) throw new Error('Contract interface is not verified; writing is disabled.');
  if (!account) throw new Error('Connect a wallet first.');
  if (isPending(ops(), account, fn, args)) throw new Error('This operation is already pending.');
  const from = account;
  if (Number(await provider.request({ method: 'eth_chainId' })) !== studionet.id) throw new Error('Switch your wallet to Studionet (61999).');
  const client: any = createClient({ chain: studionet, account: from as any, provider });
  say('Estimating fees…');
  const q = await client.estimateTransactionFeesForWrite({ address: ADDR, functionName: fn, args });
  if (!await approve(fn, Number(q.feeValue) / 1e18)) return;
  if (account !== from) throw new Error('Account changed. Review the action again.');
  say('Waiting for signature and consensus. This can take several minutes.');
  const op = await run({ id: crypto.randomUUID(), account: from, fn, args }, {
    send: () => client.writeContract({ address: ADDR, functionName: fn, args, value: 0n, fees: { distribution: q.distribution, feeValue: q.feeValue } }),
    wait, save,
  });
  await finish(op);
}

async function finish(op: Op) {
  // submit_claim: recover the exact id from this operation's unique nonce.
  if (op.fn === 'submit_claim' && op.outcome === 'success') {
    const [badge, url, , , , nonce] = op.args as string[];
    try { op.claimId = await read('get_claim_id_by_request', [op.account, badge, url, nonce]); save(op); location.hash = 'claim/' + op.claimId; }
    catch { op.note = 'Accepted; claim id not readable yet. Check again.'; save(op); }
  }
  if (op.outcome !== 'rejected') await render(); // keep the form after a rejected signature
  say({ success: 'Executed and accepted. Not final until the explorer shows Finalized.', failed: 'Transaction failed. No change was made by it.', rejected: 'Signature rejected.', unknown: 'Outcome unknown. Do not assume success; see Activity.' }[op.outcome!]);
}

const act = (label: string, fn: () => Promise<unknown>) => {
  const b = h('button', { textContent: label }) as HTMLButtonElement;
  b.onclick = async () => { b.disabled = true; try { await fn(); } catch (e: any) { say(explain(e)); } b.disabled = false; };
  return b;
};
const input = (name: string, label: string, props: any = {}) => h('label', {}, label, h('input', { name, ...props }));
const form = (label: string, fields: Node[], go: (v: (n: string) => string) => Promise<unknown>) => {
  const f = h('form', {}, ...fields) as HTMLFormElement;
  f.append(act(label, async () => { if (f.reportValidity()) await go(n => ((f.elements.namedItem(n) as HTMLInputElement).value).trim()); }));
  f.onsubmit = e => e.preventDefault();
  return f;
};
const url = (n: string, l: string, required = true, value = '') => input(n, l, { type: 'url', pattern: 'https://.*', maxLength: limits.max_url_chars, required, value });
const extras = (v: (n: string) => string) => [v('e1'), v('e2')].filter(Boolean);
const evidence = (c?: any, min = 1) => [url('primary', 'Evidence page (https)', true, c?.primary_url),
  url('control', 'Control page, if different', false, c && c.control_url !== c.primary_url ? c.control_url : ''),
  url('e1', min > 1 ? 'Extra source on a different site (required)' : 'Extra source 1', min > 1, c?.extra_urls[0]), url('e2', 'Extra source 2', false, c?.extra_urls[1])];
function sources(v: (n: string) => string, badge: string): [string, string, string[]] {
  const out: [string, string, string[]] = [v('primary'), v('control'), extras(v)];
  const error = evidenceError(...out, catalog.badges[badge].min_independent_sources);
  if (error) throw new Error(error);
  return out;
}
// Security-print rosette: each badge has its own petal count.
const PETALS: Record<string, number> = { LIVE_BUILDER: 9, OPEN_SOURCE_CONTRIBUTOR: 12, TECHNICAL_AUTHOR: 15, SECURITY_RESEARCHER: 18, COMMUNITY_CREATOR: 24 };
function seal(badge: string, state = '') {
  const n = PETALS[badge] || 6, el = h('span', { className: `medal ${badge} ${state}`, ariaHidden: 'true' });
  const mark = badge.split('_').map(w => w[0]).join('').replace(/[^A-Z]/g, '');
  el.innerHTML = `<svg viewBox="0 0 100 100" fill="none" stroke="currentColor"><g stroke-width=".5">${Array.from({ length: n }, (_, i) => `<ellipse cx="50" cy="50" rx="45" ry="17" transform="rotate(${i * 180 / n} 50 50)"/>`).join('')}</g><circle cx="50" cy="50" r="48"/><circle class="core" cx="50" cy="50" r="19"/><text x="50" y="55" text-anchor="middle" stroke="none" fill="currentColor">${mark}</text></svg>`;
  return el;
}
const order = () => Object.keys(ABOUT).filter(k => catalog.badges[k]).concat(Object.keys(catalog.badges).filter(k => !ABOUT[k]));

async function overview() {
  const chain = await reader.request({ method: 'eth_chainId' }).then(Number).catch(() => 0);
  const ids: number[] = account ? await read('list_claims_by_claimant', [account, 0, limits.page_size_max]) : [];
  const claims = await Promise.all(ids.slice(0, 4).map(async i => asClaim(await read('get_claim', [i]))));
  const row = (k: string, v: string, ok: boolean) => h('li', { className: ok ? 'ok' : 'bad' }, h('span', {}, k), h('b', {}, v));
  return [h('section', { className: 'hero' },
      h('div', {}, h('h1', {}, 'Credentials for work anyone can check'), h('p', {}, 'Show public evidence, prove you control a page, and let GenLayer validators assess it.'),
        h('a', { className: 'btn', href: '#explore', textContent: 'Choose a badge' })), seal('SECURITY_RESEARCHER', 'hero-medal')),
    h('div', { className: 'cols' },
      h('section', { className: 'panel' }, h('h2', {}, 'Network'), h('ul', { className: 'health' },
        row('Studionet chain ID', chain ? String(chain) : 'Not reported', chain === studionet.id),
        row('Contract reads', 'Responding', true),
        row('Contract schema', verified ? 'Matches' : 'Not verified', verified)),
        h('a', { href: `${EXPLORER}/address/${ADDR}`, target: '_blank', rel: 'noopener', textContent: 'View contract in explorer' })),
      h('section', { className: 'panel' }, h('h2', {}, 'Your claims'),
        !account ? h('p', {}, 'Connect a wallet to see your claims. Public passports work without one.') :
        !ids.length ? h('p', {}, 'No claims yet. Choose a badge to make your first one.') :
        h('ul', { className: 'rows' }, ...claims.map(c => h('li', {}, seal(c.badge, c.state), h('a', { href: '#claim/' + c.claim_id, textContent: `${title(c.badge)}, claim ${c.claim_id}` }), h('span', { className: 'chip ' + c.state }, STATE[c.state] || c.state)))),
        !!account && h('button', { className: 'ghost', textContent: 'Copy my address', onclick: () => navigator.clipboard.writeText(account).then(() => say('Address copied.')) }))),
    h('h2', { className: 'section' }, 'How a badge is issued'),
    h('ol', { className: 'flow' }, ...[['Submit evidence', 'A public page and your handle.'], ['Prove control', 'Publish your code on a page only you can edit.'], ['Evaluation', 'Validators assess the evidence against the criteria.'], ['Review window', `${Math.round(limits.review_window_seconds / 86400)} days for challenges, then finalize.`]].map(([t, d]) => h('li', {}, h('b', {}, t), h('p', {}, d)))),
    h('p', { className: 'note' }, 'A badge records control of a public page and evidence observed at evaluation time. It does not prove legal identity, ownership or authorship, and it cannot be revoked.')];
}

function explore() {
  return [h('h1', {}, 'Explore badges'), h('p', {}, 'Every criterion must be met. Badges do not prove legal identity, ownership or authorship.'),
    h('div', { className: 'catalog' }, ...order().map(k => h('article', { className: 'panel' }, seal(k), h('h2', {}, title(k)), h('p', {}, ABOUT[k] || ''),
      h('details', {}, h('summary', {}, 'Criteria'), h('ul', {}, ...catalog.badges[k].criteria.map((c: string) => h('li', {}, title(c)))), h('p', {}, `Independent sources: ${catalog.badges[k].min_independent_sources}`)),
      h('a', { className: 'btn', href: '#new/' + k, textContent: 'Request badge' }))))];
}

function create(badge: string) {
  if (!catalog.badges[badge]) return explore();
  const min = catalog.badges[badge].min_independent_sources;
  const nonce = crypto.randomUUID().replace(/-/g, '').slice(0, limits.max_nonce_chars);
  const panes = [h('fieldset', {}, h('legend', {}, 'Add your evidence'), ...evidence(undefined, min)),
    h('fieldset', { hidden: true }, h('legend', {}, 'Name your public handle'), input('handle', 'Public handle', { required: true, maxLength: limits.max_handle_chars }), h('p', {}, 'A page you control must show this handle.')),
    h('fieldset', { hidden: true })];
  const track = h('ol', { className: 'steps' }, ...['Badge', 'Evidence', 'Handle', 'Review'].map((t, i) => h('li', { className: i < 2 ? 'done' : '' }, t)));
  const f = h('form', { className: 'panel' }, ...panes) as HTMLFormElement;
  const v = (name: string) => (f.elements.namedItem(name) as HTMLInputElement).value.trim();
  let at = 0;
  const show = (i: number) => { at = i; panes.forEach((p, k) => p.hidden = k !== i); [...track.children].forEach((li, k) => li.className = k <= i + 1 ? 'done' : ''); back.hidden = !i; next.textContent = i < 2 ? 'Continue' : 'Estimate fee and sign'; };
  const back = act('Back', async () => show(at - 1)) as HTMLButtonElement;
  back.type = 'button'; back.className = 'ghost'; back.hidden = true;
  const next = act('Continue', async () => {
    if (![...panes[at].querySelectorAll('input')].every(x => x.reportValidity())) return;
    const [primary, control, extra] = sources(v, badge);
    if (at === 2) return write('submit_claim', [badge, primary, control, extra, v('handle'), nonce]);
    if (at === 1) {
      const fact = (k: string, x: string) => [h('dt', {}, k), h('dd', {}, x)];
      panes[2].replaceChildren(h('legend', {}, 'Check what you will sign'), h('dl', {}, ...fact('Badge', title(badge)), ...fact('Evidence', primary), ...fact('Control page', control || 'Same as evidence'), ...fact('Extra sources', extra.join(', ') || 'None'), ...fact('Handle', v('handle'))), h('p', {}, 'You pay a network fee. The contract receives no payment.'));
    }
    show(at + 1);
  });
  f.onsubmit = e => e.preventDefault();
  f.append(h('div', { className: 'actions' }, back, next));
  return [h('div', { className: 'head' }, seal(badge), h('div', {}, h('h1', {}, title(badge)), h('p', {}, ABOUT[badge] || ''))), track, f];
}

function approve(fn: string, fee: number) {
  return new Promise<boolean>(done => {
    const d = h('dialog', {}, h('h2', {}, 'Approve the fee'), h('p', {}, `${title(fn)}. Fee deposit: ${fee} GEN.`),
      h('form', { method: 'dialog', className: 'actions' }, h('button', { value: 'no', className: 'ghost', textContent: 'Cancel' }), h('button', { value: 'yes', textContent: 'Sign transaction' }))) as HTMLDialogElement;
    d.onclose = () => { done(d.returnValue === 'yes'); d.remove(); };
    document.body.append(d); d.showModal();
  });
}

/** A missing final credential and a failed request are different answers. */
async function finality(id: number) {
  try { await read('get_credential', [id], true); return 'final'; }
  catch (e: any) { return String(e?.message).includes('NOT_FOUND') ? 'provisional' : 'finality unavailable'; }
}

async function passport(wallet: string, offset: number) {
  const ids: number[] = await read('list_claims_by_claimant', [wallet, offset, limits.page_size_max]);
  const claims = await Promise.all(ids.map(async i => asClaim(await read('get_claim', [i]))));
  const status = new Map(await Promise.all(claims.filter(c => c.state === 'APPROVED').map(async c => [c.claim_id, await finality(c.claim_id)] as const)));
  const card = (c: any) => h('article', {}, seal(c.badge, c.state), h('h3', {}, title(c.badge)), h('p', {}, (STATE[c.state] || c.state) + (status.has(c.claim_id) ? ` (${status.get(c.claim_id)})` : '')), h('a', { href: '#claim/' + c.claim_id, textContent: 'Claim ' + c.claim_id }));
  const done = claims.filter(c => c.state === 'APPROVED'), rest = claims.filter(c => c.state !== 'APPROVED');
  return [h('section', { className: 'cover' }, h('h1', {}, 'Impact passport'), h('p', {}, wallet)),
    h('h2', {}, 'Issued badges'), done.length ? h('div', { className: 'grid' }, ...done.map(card)) : h('p', {}, 'No badges issued on this page of claims.'),
    !!rest.length && h('h2', {}, 'Claims not issued'), !!rest.length && h('div', { className: 'grid' }, ...rest.map(card)),
    ids.length === limits.page_size_max && h('a', { href: `#passport/${wallet}/${offset + ids.length}`, textContent: 'Next page' })];
}

async function claim(id: number) {
  const c = asClaim(await read('get_claim', [id]));
  const mine = account.toLowerCase() === c.claimant.toLowerCase();
  const open = Date.now() / 1000 < c.review_deadline;
  const status = c.state === 'APPROVED' ? await finality(id) : '';
  const step = ({ SUBMITTED: 1, NEEDS_MORE_EVIDENCE: 1, IN_REVIEW: 2, CHALLENGED: 2, APPROVED: 4 } as Record<string, number>)[c.state];
  const link = (u: string) => h('p', {}, u.startsWith('https://') ? h('a', { href: u, textContent: u, target: '_blank', rel: 'noopener noreferrer' }) : u);
  const ch = c.challenge_count ? await read('get_challenge', [id, c.challenge_count]) : null;
  const fact = (k: string, ...v: Kid[]) => [h('dt', {}, k), h('dd', {}, ...v)];
  return [h('div', { className: 'head' }, seal(c.badge, c.state), h('div', {}, h('h1', {}, title(c.badge)),
      h('p', { className: 'stamp ' + c.state }, STATE[c.state] || c.state, !!status && ` (${status})`))),
    step !== undefined && h('ol', { className: 'steps' }, ...['Submitted', 'Evaluation', 'Review window', 'Badge issued'].map((t, i) =>
      h('li', { className: i < step ? 'done' : '', ariaCurrent: i === step ? 'step' : null }, t))),
    c.state === 'SUBMITTED' && h('section', { className: 'marker' },
      h('p', {}, 'Publish this exact code on a page only you can edit and that shows your handle (your profile, bio, gist or own site). It can be the evidence page itself or the control URL you gave.'),
      h('code', {}, c.marker), ' ', act('Copy code', async () => { await navigator.clipboard.writeText(c.marker); say('Code copied.'); })),
    h('dl', {}, ...fact('Claim', String(id)), ...fact('Wallet', c.claimant), ...fact('Handle', c.handle), ...fact('Evidence', link(c.primary_url)),
      ...(c.control_url !== c.primary_url ? fact('Control page', link(c.control_url)) : []), ...(c.extra_urls.length ? fact('Extra sources', ...c.extra_urls.map(link)) : []),
      ...fact('Evidence commitment', c.primary_commit || 'Not evaluated'), ...(c.review_deadline > 0 ? fact('Review deadline', new Date(c.review_deadline * 1000).toLocaleString('en')) : [])),
    !!c.result_json && h('h2', {}, 'Evaluation'), !!c.result_json && h('ul', { className: 'checks' }, ...summary(c.result_json).map(t => h('li', {}, t))),
    ch && h('p', {}, `Latest challenge: ${title(ch.reason)}, ${title(ch.state)}`),
    !!ch?.result_json && h('ul', {}, ...challengeSummary(ch.result_json).map(t => h('li', {}, t))),
    h('p', {}, 'Evidence is not re-checked at finalization, and badges cannot be revoked.'),
    !mine && ['SUBMITTED', 'NEEDS_MORE_EVIDENCE'].includes(c.state) && h('p', {}, 'Connect the claimant wallet to continue this claim.'),
    mine && c.state === 'SUBMITTED' && act('Evaluate claim', () => write('evaluate_claim', [id])),
    mine && ['SUBMITTED', 'NEEDS_MORE_EVIDENCE'].includes(c.state) && (c.evidence_version < limits.max_evidence_versions
      ? form('Update evidence', evidence(c, catalog.badges[c.badge].min_independent_sources), v => write('update_evidence', [id, ...sources(v, c.badge)]))
      : h('p', {}, 'This claim reached its limit of evidence versions.')),
    c.state === 'CHALLENGED' && act('Resolve challenge', () => write('resolve_challenge', [id])),
    c.state === 'IN_REVIEW' && !open && act('Finalize claim', () => write('finalize_claim', [id])),
    !!account && !mine && c.state === 'IN_REVIEW' && open && form('Challenge claim', [h('label', {}, 'Reason', h('select', { name: 'reason' }, ...catalog.challenge_reasons.map((r: string) => h('option', { value: r, textContent: title(r) })))), url('proof', 'Counter-evidence (https)')], v => { if (v('proof') === c.primary_url) throw new Error('Counter-evidence must differ from the claim evidence.'); return write('challenge_claim', [id, v('reason'), v('proof')]); })];
}

const activity = () => [h('h1', {}, 'Activity'), h('p', {}, 'Transactions started in this browser.'),
  ...ops().map(o => h('p', {}, `${title(o.fn)}: ${o.outcome || 'pending'}. ${o.note || ''} `,
    !!o.claimId && h('a', { href: '#claim/' + o.claimId }, 'Claim ' + o.claimId + ' '),
    !!o.hash && h('a', { href: `${EXPLORER}/tx/${o.hash}`, target: '_blank', rel: 'noopener' }, 'Explorer '),
    !o.hash && o.fn === 'submit_claim' && o.outcome === 'unknown' && act('Look up by nonce', async () => {
      const [badge, u, , , , nonce] = o.args as string[];
      o.claimId = await read('get_claim_id_by_request', [o.account, badge, u, nonce]); o.outcome = 'success'; o.note = 'Recovered by nonce.'; save(o); await render();
    }),
    !!o.hash && act('Check again', async () => finish(await track(o, { wait, save })))))];

let seq = 0;
async function render() {
  const mySeq = ++seq, [page, n] = location.hash.slice(1).split('/');
  $('#wallet').replaceChildren(account ? h('span', {}, `${account.slice(0, 6)}…${account.slice(-4)} `) : '',
    ...(account ? [act('Disconnect', async () => { remember(''); account = ''; render(); })] :
      [...(wallets.size ? wallets : new Map((window as any).ethereum ? [['wallet', (window as any).ethereum]] : []))].map(([name, p]) => act('Connect ' + name, async () => { await connect(p); remember(name); }))));
  if (account && Number(await provider.request({ method: 'eth_chainId' })) !== studionet.id)
    $('#wallet').append(' Wrong network ', act('Switch to Studionet', () => connect(provider)));
  if (!account && !wallets.size && !(window as any).ethereum)
    $('#wallet').replaceChildren(h('span', {}, 'No browser wallet found. You can still view passports.'));
  if (!catalog) return;
  try {
    document.querySelectorAll('nav a').forEach(a => a.setAttribute('aria-current', a.getAttribute('href') === '#' + page ? 'page' : 'false'));
    $('#net').textContent = 'Studionet connected'; $('#net').className = 'chip APPROVED';
    const nodes = page === 'claim' ? await claim(Number(n)) : page === 'explore' ? explore() : page === 'new' ? create(n) : page === 'activity' ? activity()
      : page === 'mine' ? (account ? await passport(account, Number(n || 0)) : [h('h1', {}, 'My claims'), h('p', {}, 'Connect a wallet to see your claims.')])
      : page === 'passport' ? (n ? await passport(n, Number(location.hash.split('/')[2] || 0)) : [h('h1', {}, 'Public passport'), h('p', {}, 'Look up any wallet. No connection needed.'), form('View passport', [input('w', 'Wallet address', { required: true, pattern: '0x[0-9a-fA-F]{40}' })], async v => { location.hash = 'passport/' + v('w'); })])
      : await overview();
    if (mySeq === seq) $('main').replaceChildren(...nodes.filter(Boolean) as Node[]);
  } catch (e: any) { if (mySeq === seq) $('main').replaceChildren(h('p', {}, 'Data unavailable: ' + explain(e))); }
}

// The wallet controls never depend on the RPC being reachable.
(async () => {
  ops().filter(o => !o.hash && !o.outcome).forEach(o => save({ ...o, outcome: 'unknown', note: 'Page closed before a transaction id was received.' }));
  addEventListener('hashchange', render); await render();
  try { [catalog, limits] = await Promise.all([read('get_catalog'), read('get_limits')]); }
  catch (e: any) {
    $('#net').textContent = 'Studionet unavailable'; $('#net').className = 'chip REJECTED';
    say('Cannot reach the contract on Studionet: ' + (e.shortMessage || e.message));
    $('main').replaceChildren(act('Retry', async () => location.reload()));
    return;
  }
  try {
    const live = await reader.getContractSchema(ADDR);
    const sig = (m: any) => Object.entries<any>(m).map(([k, v]) => k + JSON.stringify(v.params.map((p: any) => p[1])) + v.readonly).sort().join();
    verified = sig(live.methods) === sig(schema.methods);
    say(verified ? '' : 'Deployed schema differs from the repository schema. Writing is disabled.');
  } catch (e: any) { say('Could not check the contract schema, so writing is disabled: ' + (e.shortMessage || e.message)); }
  render();
})();
