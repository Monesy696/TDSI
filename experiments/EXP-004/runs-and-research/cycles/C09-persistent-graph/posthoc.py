import collections,json,sys
from pathlib import Path
z=json.loads(Path(sys.argv[1]).read_text())
out={}
for arm in ['quotient','ordinary_scc','hash']:
 both=new_both=adds=lost=0
 span=collections.Counter()
 for s,w in z['instances'].items():
  a=w[arm]
  lost+=sum(v=='valid' and a[2]['checkpoint_score'][k]!='valid'
            for k,v in a[0]['checkpoint_score'].items())
  for k,tag in a[2]['checkpoint_score'].items():
   if tag=='valid':
    x,y=k.split(':')
    plan=a[2]['policy'][x][y]
    new=a[1]['checkpoint_score'][k]=='refused'
    if new: adds+=1
    if {'1','2'}<=set(plan):
     both+=1
     new_both+=new
  for k in (1,2):
   span[k]+=len({w['quotient'][k]['groups'][x] for x,t,_ in a[k]['snapshot'] if t==k})
 out[arm]=dict(final_calls_with_both_upper_actions=both,
               new_from_checkpoint2_calls_with_both_upper_actions=new_both,
               new_total_from_checkpoint2=adds,lost_since_checkpoint1=lost,
               source_group_probe_coverage_count_by_upper_stage=span)
print(json.dumps(out,sort_keys=True,indent=2))
