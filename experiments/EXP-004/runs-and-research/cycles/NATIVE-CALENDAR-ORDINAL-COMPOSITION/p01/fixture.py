import json
def wire(o):return json.dumps(o,sort_keys=True,separators=(",",":")).encode()
RULES={
 "last-workday-late":[[0,1,2,3,4],[27,28,29,30,31],[-1]],
 "signed-days":[[0,2,4],[-1,-2,-3,-5,-6],[-1,1]],
 "second-rare":[[0,2,4],[28,29,30,31],[2]],
 "penultimate-in-band":[[1,4],[1,2,3,4,5,6,7,8,13],[-2]],
}
ARMS=("learned-typed","ordinary-native","position-before-filters","clip-before-position","count-empty","no-composition")
# None = no COUNT limit. All native count anchors themselves satisfy the stated rule.
BOUNDS=[
 ("middle-view",RULES["last-workday-late"],[2051,1,1],[2051,3,30],[2051,5,28],None),
 ("short-visibility",RULES["signed-days"],[2073,1,1],[2073,5,28],[2073,6,24],None),
 ("leap-window",RULES["second-rare"],[2098,1,1],[2098,1,1],[2099,4,29],None),
 ("cross-century",RULES["penultimate-in-band"],[2199,1,1],[2199,11,1],[2200,3,6],None),
 ("skip-invalid-count",[[0,1,2,3,4],[31],[-1]],[2030,1,31],[2030,1,31],[2032,12,31],6),
 ("leap-century-count",[list(range(7)),[29],[1]],[2092,2,29],[2092,2,29],[2107,1,1],3),
 ("leap-month-only-count",[list(range(7)),[29],[1]],[2092,2,29],[2092,2,29],[2107,1,1],3),
]
# February-only rule in the final fixture, to cross the non-leap year 2100.
ONLY_MONTH={"leap-month-only-count":2}
DEV=[
 ["weekday",1989,6,[[0,2],None,None]],
 ["signed-day",1995,2,[None,[31,-2],None]],
 ["ordinal",1994,1,[None,[2,11,29],[-1,1]]],
]
OLDTEST=[
 ["weekday",2083,7,[[1,4],None,None]],
 ["signed-day",2096,2,[None,[31,29,-3],None]],
 ["ordinal",2077,11,[None,[2,9,27],[-2,1]]],
]
def months(lo,hi):
 for t in range(lo,hi):
  yield (t//12,t%12+1)
def index(y,m):return y*12+m-1
