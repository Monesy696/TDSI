import importlib.util
from pathlib import Path
_parent=Path(__file__).resolve().parent.parent/"routing"/"trial.py"
_s=importlib.util.spec_from_file_location("tz_route_quotes",_parent)
_m=importlib.util.module_from_spec(_s)
_s.loader.exec_module(_m)
acquire=_m.acquire
