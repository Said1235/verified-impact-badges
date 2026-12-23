export type Outcome = 'success' | 'failed' | 'unknown' | 'rejected';
export type Op = { id: string; account: string; fn: string; args: unknown[]; hash?: string; outcome?: Outcome; note?: string; claimId?: number };

export function classify(r: any): Outcome {
  if (r?.statusName === 'UNDETERMINED') return 'failed';
  if (!['ACCEPTED', 'FINALIZED'].includes(r?.statusName)) return 'unknown';
  // Studio reports execution on the leader receipt instead of txExecutionResultName.
  const x = r.txExecutionResultName ?? [r.consensus_data?.leader_receipt ?? []].flat()[0]?.execution_result;
  if (x === 'FINISHED_WITH_RETURN' || x === 'SUCCESS') return 'success';
  return x === 'FINISHED_WITH_ERROR' || x === 'ERROR' ? 'failed' : 'unknown';
}
/** Each operation is bound to its own hash. Nothing is inferred from claim lists. */
export async function run(op: Op, io: { send(): Promise<string>; wait(h: string): Promise<any>; save(o: Op): void }) {
  io.save(op);
  try { op.hash = await io.send(); }
  catch (e: any) {
    op.outcome = e?.code === 4001 || e?.cause?.code === 4001 ? 'rejected' : 'unknown';
    op.note = String(e?.shortMessage || e?.message || e);
    io.save(op); return op;
  }
  io.save(op);
  return track(op, io);
}
export async function track(op: Op, io: { wait(h: string): Promise<any>; save(o: Op): void }) {
  try { op.outcome = classify(await io.wait(op.hash!)); }
  catch (e: any) { op.outcome = 'unknown'; op.note = String(e?.message || e); }
  io.save(op); return op;
}
export const plain = (v: any): any =>
  typeof v === 'bigint' ? Number(v) : v instanceof Map ? plain(Object.fromEntries(v))
  : Array.isArray(v) ? v.map(plain) : v && typeof v === 'object' ? Object.fromEntries(Object.entries(v).map(([k, x]) => [k, plain(x)])) : v;

/** Client-side mirror of the contract's evidence rules. The contract stays authoritative. */
export function evidenceError(primary: string, control: string, extra: string[], minSources: number): string | null {
  const norm = (u: string) => { try { const x = new URL(u); x.hash = ''; return x.protocol === 'https:' ? x : null; } catch { return null; } };
  const all = [primary, ...(control ? [control] : []), ...extra].map(norm);
  if (all.some(u => !u)) return 'Every source must be a valid https URL.';
  const taken = all.slice(0, control ? 2 : 1).map(u => u!.href);
  for (const u of extra.map(norm)) { if (taken.includes(u!.href)) return 'Each extra source must be a different URL.'; taken.push(u!.href); }
  if (minSources > 1 && !extra.some(u => norm(u)!.hostname !== all[0]!.hostname)) return 'This badge needs an extra source on a different site.';
  return null;
}
/** Same unfinished request, ignoring the fresh nonce of a submission. */
export const isPending = (ops: Op[], account: string, fn: string, args: unknown[]) => {
  const key = (a: unknown[]) => JSON.stringify(fn === 'submit_claim' ? a.slice(0, -1) : a);
  return ops.some(o => !o.outcome && o.account === account && o.fn === fn && key(o.args) === key(args));
};
