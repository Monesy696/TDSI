"""Structural risk checks on the derived evidence ledger (not a re-oracle)."""
import hashlib,json,sys
from pathlib import Path
raw=Path(sys.argv[1]).read_bytes(); x=json.loads(raw)
assert len(x['pins'])==7
normal=x['gt']['normal']; a=normal['ref']; b=normal['ordinary']
assert a==b and a['local_old_calls']>0 and a['contract_pass']
assert a['requests']==normal['cold']['requests']==x['gt']['max_calls']==2
assert a['wire']>normal['cold']['wire'] and a['wire']>normal['save']['wire']
assert [v['key'] for v in a['trace'] if v['ok'] and v['scope_match']]==['blue','topology']
assert [v['key'] for v in normal['cold']['trace']]==['orange','blue']
assert normal['save']['output_refused'] and normal['cold']['output_refused']
assert x['scan']['normal_digest_equal']
assert x['scan']['rows']['asymmetric']['test']['refuse']==x['scan']['rows']['aligned']['test']['exact']
assert x['fma']['discordant']>0 and len(x['fma']['rows'])==3
for f in x['fma']['rows']:
    assert f['terminal_vector_equal'] and f['whole_transcript_equal']
    assert f['arms']['construct']['disputed']['exact']==f['arms']['ordinary']['disputed']['exact']==x['fma']['discordant']
    assert f['arms']['fixed']['disputed']['refused']==x['fma']['discordant']
assert x['fma']['stale']['refused']==x['fma']['discordant']
u=x['unicode']; assert u['matched_complete_vectors']==len(u['rows'])
assert u['identical_receipts_across_out_of_model']
fault=next(r for r in u['rows'] if r['fault']=='out_of_model')
assert fault['arms']['factorized']['wrong']>0
for category in ('d1','d2'):
    summary=x[category]['aggregate']
    assert summary['candidate']['net']<summary['ordinary']['net']
    assert summary['no-index']['net']==summary['candidate']['net']
    assert summary['no-reserve']['net']<summary['candidate']['net']
c=x['causal_structure_repeat']
a=x['d1']['worlds']; b=x['d2']['worlds']
assert c['paired_trajectories']==sum(len(v) for v in a.values()) and set(a)==set(b)
assert {tuple(k) for k in c['mismatching_contract_sets']}=={(w,r) for w,v in a.items() for r,z in v.items() if z['ids']!=b[w][r]['ids']}
assert {tuple(k) for k in c['mismatching_event_choices']}=={(w,r) for w,v in a.items() for r,z in v.items() if z['decisions']!=b[w][r]['decisions']}
assert x['cldr']['adaptation_arms_run']==0 and x['cldr']['included_as_zero_effect'] is False
print(json.dumps({'structural_audit':'PASS','ledger_sha256':hashlib.sha256(raw).hexdigest(),'scope':'archive only without rerunning source oracles'},sort_keys=True))
