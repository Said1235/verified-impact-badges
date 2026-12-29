import { expect, test } from 'vitest';
import { classify, evidenceError, isPending, run, type Op } from '../src/core';
const op = (id: string): Op => ({ id, account: '0x1', fn: 'submit_claim', args: [] });
const ok = { statusName: 'ACCEPTED', txExecutionResultName: 'FINISHED_WITH_RETURN' };
test('failed send never reuses an earlier record', async () => {
  const r = await run(op('b'), { send: async () => { throw new Error('rpc down'); }, wait: async () => ok, save() {} });
  expect([r.outcome, r.hash, r.claimId]).toEqual(['unknown', undefined, undefined]);
});
test('overlapping operations keep their own hash', async () => {
  const io = (h: string, res: any) => ({ send: async () => h, wait: async (x: string) => (x === h ? res : null), save() {} });
  const [a, b] = await Promise.all([run(op('a'), io('0xa', ok)), run(op('b'), io('0xb', { ...ok, txExecutionResultName: 'FINISHED_WITH_ERROR' }))]);
  expect([a.outcome, b.outcome]).toEqual(['success', 'failed']);
});
test('Studio receipts are read from the leader receipt', () => {
  const r = (execution_result: string) => ({ statusName: 'ACCEPTED', consensus_data: { leader_receipt: [{ execution_result }] } });
  expect([classify(r('SUCCESS')), classify(r('ERROR'))]).toEqual(['success', 'failed']);
});
test('evidence rules', () => {
  expect(evidenceError('https://github.com/Ana/app', 'ana', 'LIVE_BUILDER')).toBeNull();
  expect(evidenceError('https://github.com/a--b/app', 'a--b', 'LIVE_BUILDER')).toContain('username');
  expect(evidenceError('https://github.com/bob/app', 'ana', 'LIVE_BUILDER')).toContain('belong');
  expect(evidenceError('https://github.com/ana/app/pull/2', 'ana', 'OPEN_SOURCE_CONTRIBUTOR')).toContain('do not own');
  expect(evidenceError('https://example.com/a', 'ana', 'TECHNICAL_AUTHOR')).toContain('GitHub');
});
test('a repeated submission is pending even with a new nonce', () => {
  const list = [{ ...op('a'), args: ['B', 'u', 'nonce1'] }];
  expect(isPending(list, '0x1', 'submit_claim', ['B', 'u', 'nonce2'])).toBe(true);
  expect(isPending(list, '0x2', 'submit_claim', ['B', 'u', 'nonce2'])).toBe(false);
});
