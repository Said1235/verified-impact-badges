// MOCK chain data for layout testing only. Never imported by the app.
import { abi } from 'genlayer-js';
import { execSync } from 'node:child_process';
const badges = JSON.parse(execSync(`python3 -c "
import ast,json
src=open('contracts/proof_of_impact_badges.py').read()
ns={}
for n in ast.parse(src).body:
    if isinstance(n,ast.Assign):
        try: exec(ast.get_source_segment(src,n),ns)
        except Exception: pass
print(json.dumps({k:{'criteria':list(v),'evidence_kinds':[]} for k,v in ns['BADGES'].items()}))
"`));
const claim = (id, badge, state) => ({ claim_id: id, claimant: '0x' + '1'.repeat(40), badge, state, criteria_version: 1, evidence_version: 1, handle: 'mock-handle', evidence_kind: 'repo', proof_url: 'https://api.github.com/users/mock-handle', marker: 'poi1-' + '0'.repeat(32), primary_url: 'https://github.com/mock-handle/a-very-long-repository-name-that-must-wrap', primary_commit: state === 'SUBMITTED' ? '' : 'f'.repeat(64), review_deadline: 0, challenge_count: 0,
  result_json: state === 'SUBMITTED' ? '' : JSON.stringify({ decision: 'SUPPORTED', control: 'PROVEN', criteria: badges[badge].criteria.map(c => [c, 'MET']), sources: [{ role: 'PRIMARY', status: 'OK' }], reasons: [] }) });
const hex = v => Buffer.from(abi.calldata.encode(v)).toString('hex');
console.log(JSON.stringify({ get_catalog: hex({ badges, challenge_reasons: ['FAKE_EVIDENCE'] }),
  get_limits: hex({ review_window_seconds: 604800, max_url_chars: 512, max_handle_chars: 64, max_nonce_chars: 32, page_size_max: 50 }),
  list_claims_by_claimant: hex([1, 2]), get_credential: hex({ claim_id: 1 }),
  'claim:1': hex(claim(1, 'OPEN_SOURCE_CONTRIBUTOR', 'APPROVED')), 'claim:2': hex(claim(2, 'TECHNICAL_AUTHOR', 'SUBMITTED')) }));
