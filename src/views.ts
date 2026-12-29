export type Claim = { claim_id: number; claimant: string; badge: string; state: string; criteria_version: unknown; handle: string; marker: string; primary_url: string; primary_commit: string; result_json: string; review_deadline: number; challenge_count: number; evidence_version: number };
export function asClaim(v: any): Claim {
  if (typeof v?.claimant !== 'string' || typeof v.state !== 'string' || typeof v.badge !== 'string' || typeof v.marker !== 'string') throw new Error('Unexpected claim data from the contract.');
  return v;
}
export const title = (s: string) => s.toLowerCase().replace(/_/g, ' ').replace(/^./, c => c.toUpperCase());
export const ABOUT: Record<string, string> = {
  LIVE_BUILDER: 'Your own GitHub repository with GitHub Pages enabled.',
  OPEN_SOURCE_CONTRIBUTOR: 'A merged pull request you opened in a repository you do not own.',
  TECHNICAL_AUTHOR: 'Your own repository of original technical writing, with a meaningful README.',
  SECURITY_RESEARCHER: 'Your own repository documenting a finding. Never include exploit details or private data.',
  COMMUNITY_CREATOR: 'Your own repository showing your community work, with a meaningful README.',
};
/** Eligibility rules the contract enforces before the model sees anything. */
export const requirements = (badge: string, maxCommits: number) => badge === 'OPEN_SOURCE_CONTRIBUTOR'
  ? ['The pull request is merged and you opened it.', 'The public repository is not yours.', `It has at most ${maxCommits} commits, all attributed to you.`]
  : ['The public repository is yours and is not a fork.', 'More than half of its latest 30 commits are attributed to you.', 'It has a meaningful README.', ...(badge === 'LIVE_BUILDER' ? ['GitHub Pages is enabled.'] : [])];
export const STATE: Record<string, string> = {
  SUBMITTED: 'Waiting for evaluation', IN_REVIEW: 'In review, open to challenges', CHALLENGED: 'Challenged',
  NEEDS_MORE_EVIDENCE: 'Needs more evidence', REJECTED: 'Rejected', APPROVED: 'Approved',
};
const CODES: Record<string, string> = {
  HTTP_3XX: 'GitHub redirected this request. Check that the URL is current.', TOO_LARGE: 'The content is too large to evaluate.', UNSUPPORTED_TYPE: 'The content type is not supported.',
  UNSUPPORTED_EVIDENCE: 'Only GitHub repositories and pull requests are accepted.', EVIDENCE_KIND_NOT_ALLOWED: 'This badge needs a different kind of GitHub evidence.',
  HANDLE_MISMATCH: 'The repository must belong to your GitHub username.', OWN_REPOSITORY: 'The pull request must be in a repository you do not own.',
  NOT_OWNED: 'GitHub does not attribute this to your account.', NOT_AUTHORED: 'The commits are not mostly yours.', NOT_MERGED: 'The pull request is not merged.',
  NOT_PUBLISHED: 'Enable GitHub Pages for this repository.', TOO_SHORT: 'The README is missing or too short.', HTTP_4XX: 'GitHub could not return this item, or its README is missing.',
  BAD_BADGE: 'This badge is not in the catalog.',
  BAD_HANDLE: 'The handle is not valid.',
  BAD_NONCE: 'The request code is not valid.',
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
  BAD_URL: 'The contract does not accept one of these URLs.', BAD_STATE: 'The claim is not in a state that allows this.',
  WINDOW_CLOSED: 'The challenge window has closed.', WINDOW_OPEN: 'The review window is still open.', NOT_CLAIMANT: 'Only the claimant can do this.',
  TOO_MANY_VERSIONS: 'This claim reached its limit of evidence versions.', NOT_FOUND: 'Not found on the contract.',
  SOURCE_UNAVAILABLE: 'A source site failed. Nothing changed; try again later.', SOURCE_UNREACHABLE: 'A source site is unreachable. Nothing changed; try again later.',
  CONTROL_NOT_PROVEN: 'The code was not found in your GitHub bio.', SOURCE_UNUSABLE: 'A source could not be used.',
  CRITERION_NOT_MET: 'A criterion was not met.',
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
    return ['Decision: ' + title(r.decision), 'Control of page: ' + title(r.control), ...(r.criteria.length ? r.criteria.map(([id, v]: string[]) => `${title(id)}: ${title(v)}`) : ['Criteria were not evaluated.']),
      ...r.sources.map((s: any) => `${title(s.role)} source: ${CODES[s.status] ?? title(s.status)}`), ...r.reasons.map((c: string) => CODES[c] ?? title(c))];
  } catch { return ['The stored result could not be read.']; }
}
export function challengeSummary(json: string): string[] {
  try {
    const r = JSON.parse(json);
    return ['Outcome: ' + title(r.outcome), 'Claim evidence ' + (r.primary_unchanged ? 'unchanged' : 'changed'), ...r.sources.map((s: any) => `${title(s.role)} source: ${title(s.status)}`)];
  } catch { return ['The stored challenge result could not be read.']; }
}
