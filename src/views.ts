export type Claim = { claim_id: number; claimant: string; badge: string; state: string; criteria_version: unknown; handle: string; marker: string; primary_url: string; control_url: string; extra_urls: string[]; primary_commit: string; result_json: string; review_deadline: number; challenge_count: number; evidence_version: number };
export function asClaim(v: any): Claim {
  if (typeof v?.claimant !== 'string' || typeof v.state !== 'string' || typeof v.badge !== 'string' || !Array.isArray(v.extra_urls)) throw new Error('Unexpected claim data from the contract.');
  return v;
}
export const title = (s: string) => s.toLowerCase().replace(/_/g, ' ').replace(/^./, c => c.toUpperCase());
export const ABOUT: Record<string, string> = {
  LIVE_BUILDER: 'A real, working product. Submit the live page or its project page.',
  OPEN_SOURCE_CONTRIBUTOR: 'A substantive change that was accepted. Submit the merged contribution.',
  TECHNICAL_AUTHOR: 'Original, substantive technical writing. Submit the published article.',
  SECURITY_RESEARCHER: 'A disclosed, identifiable finding. Never submit exploit details or private data.',
  COMMUNITY_CREATOR: 'Repeated organizing or teaching. Needs a second source on another site.',
};
export const STATE: Record<string, string> = {
  SUBMITTED: 'Waiting for evaluation', IN_REVIEW: 'In review, open to challenges', CHALLENGED: 'Challenged',
  NEEDS_MORE_EVIDENCE: 'Needs more evidence', REJECTED: 'Rejected', APPROVED: 'Approved',
};
const CODES: Record<string, string> = {
  BAD_BADGE: 'This badge is not in the catalog.',
  BAD_HANDLE: 'The handle is not valid.',
  BAD_NONCE: 'The request code is not valid.',
  BAD_EXTRAS: 'The extra sources are not valid.',
  CHALLENGE_PENDING: 'A challenge is already open.',
  SELF_CHALLENGE: 'You cannot challenge your own claim.',
  BAD_REASON: 'Choose a listed challenge reason.',
  CHALLENGE_EVIDENCE_IS_CLAIM_EVIDENCE: 'Counter-evidence must differ from the claim evidence.',
  ALREADY_CHALLENGED: 'You already challenged this version of the evidence.',
  CHALLENGE_INDETERMINATE: 'The challenge could not be decided. Nothing changed.',
  ALREADY_FINAL: 'This claim is already final.',
  BAD_ADDRESS: 'The wallet address is not valid.',
  BAD_PAGE: 'That page of claims does not exist.',
  BAD_TIME: 'The contract could not read the transaction time.',
  RESULT_INVALID: 'The evaluation result was rejected. Nothing changed.',
  ACTIVE_CLAIM_EXISTS: 'You already have an active claim for this evidence.', REJECTED_EVIDENCE_REUSE: 'This evidence was already rejected for this wallet and badge.',
  BAD_URL: 'The contract does not accept one of these URLs.', DUPLICATE_URL: 'Each source must be a different URL.', BAD_STATE: 'The claim is not in a state that allows this.',
  WINDOW_CLOSED: 'The challenge window has closed.', WINDOW_OPEN: 'The review window is still open.', NOT_CLAIMANT: 'Only the claimant can do this.',
  TOO_MANY_VERSIONS: 'This claim reached its limit of evidence versions.', NOT_FOUND: 'Not found on the contract.',
  SOURCE_UNAVAILABLE: 'A source site failed. Nothing changed; try again later.', SOURCE_UNREACHABLE: 'A source site is unreachable. Nothing changed; try again later.',
  CONTROL_NOT_PROVEN: 'The marker was not found on a page matching your handle.', SOURCE_UNUSABLE: 'A source could not be used.',
  INSUFFICIENT_INDEPENDENT_SOURCES: 'Not enough independent sources.', CRITERION_NOT_MET: 'A criterion was not met.',
  CRITERION_CONTRADICTED: 'The evidence contradicts a criterion.', CRITERION_INDETERMINATE: 'A criterion could not be determined.',
  LLM_ERROR: 'The evaluation model failed. Nothing changed; try again.',
};
export const explain = (e: any) => {
  const m = String(e?.shortMessage || e?.message || e);
  return Object.entries(CODES).find(([k]) => m.includes(k))?.[1] ?? m;
};
export function summary(json: string): string[] {
  try {
    const r = JSON.parse(json);
    return ['Decision: ' + title(r.decision), 'Control of page: ' + title(r.control), 'Independent sources: ' + r.independent_sources,
      ...(r.criteria.length ? r.criteria.map(([id, v]: string[]) => `${title(id)}: ${title(v)}`) : ['Criteria were not evaluated.']),
      ...r.sources.map((s: any) => `${title(s.role)} source: ${title(s.status)}`), ...r.reasons.map((c: string) => CODES[c] ?? title(c))];
  } catch { return ['The stored result could not be read.']; }
}
export function challengeSummary(json: string): string[] {
  try {
    const r = JSON.parse(json);
    return ['Outcome: ' + title(r.outcome), 'Claim evidence ' + (r.primary_unchanged ? 'unchanged' : 'changed'), ...r.sources.map((s: any) => `${title(s.role)} source: ${title(s.status)}`)];
  } catch { return ['The stored challenge result could not be read.']; }
}
