import importlib,json,sys
from pathlib import Path
p=json.loads(input())
sys.path[:0]=p['paths']; name='tdsi_lifetime_fixture'
root=importlib.import_module(name); inner=importlib.import_module(name+'.leaf')
region='right' if Path(inner.__file__).resolve().is_relative_to(Path(p['paths'][1]).resolve()) else 'left'
print(json.dumps(dict(origin=region,regular=root.__spec__.origin is not None,values=[inner.call(x) for x in p['x']])))
