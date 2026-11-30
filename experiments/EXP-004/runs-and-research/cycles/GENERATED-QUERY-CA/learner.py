"""Learn 18 bits; experiment design and prediction only on lawful inbox information."""
import json

def key(mask):
    c = (mask >> 4) & 1
    return 9*c + mask.bit_count()-c

def representative(k):
    c, neighbors = divmod(k,9)
    positions = [0,1,2,3,5,6,7,8]
    return (c<<4) + sum(1<<i for i in positions[:neighbors])

def send(msg):
    print(json.dumps(msg),flush=True)

inp = json.loads(input())
table = {}
inspected = 0
conflict = False
for mask, label in inp['observations']:
    k = key(mask)
    if k in table and table[k] != label:
        conflict = True
    table[k] = label
if not conflict and len(table)<18:
    mode = inp['mode']
    if mode == 'abstract':
        pool = [representative(k) for k in range(18)]
    elif mode == 'ordinary':
        pool = range(512)
    elif mode == 'fixed':
        pool = inp['fixed']
    else:
        pool = []
    choices = []
    for mask in pool:
        inspected += 1
        if mask.bit_count()<=inp['maxpop']:
            if mode=='fixed' or key(mask) not in table:
                choices.append(mask)
    if choices:
        probe = min(choices)
        send({'op':'query','mask':probe})
        reply = json.loads(input())
        if reply['ok']:
            k = key(probe)
            conflict = k in table and table[k]!=reply['label']
            table[k] = reply['label']
send({'op':'commit','inspected':inspected,'known':len(table),
      'reason':'conflict' if conflict else 'complete' if len(table)==18 else 'unresolved',
      'program':[table[i] for i in range(18)] if not conflict and len(table)==18 else None})
