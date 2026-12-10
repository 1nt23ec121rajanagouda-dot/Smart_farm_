"""Offline checks of the archived source; does not start Streamlit."""
import ast
from pathlib import Path
from datetime import datetime, timedelta
import pandas as pd
import numpy as np

source = Path(__file__).with_name('app.py').read_text(encoding='utf-8')
compile(source, 'app.py', 'exec')
print('PASS: Python source compilation')
tree = ast.parse(source)
funcs = [n for n in tree.body if isinstance(n, ast.FunctionDef) and n.name in {'demo_data', 'classify'}]
for node in funcs:
    node.decorator_list = []
ns = dict(pd=pd, np=np, datetime=datetime, timedelta=timedelta)
exec(compile(ast.Module(body=funcs, type_ignores=[]), 'helpers', 'exec'), ns)
df = ns['demo_data']()
classify = ns['classify']
assert len(df) == 42 and df.plant_id.nunique() == 42
print('PASS: 42 distinct demonstration records')
assert df.stress_probability.between(0, 1).all()
print('PASS: demonstration scores within [0, 1]')
assert df.stress_probability.map(lambda x: classify(x, .5)).value_counts().to_dict() == {'Control': 29, 'Water-Deficit': 13}
print('PASS: default threshold yields 29 Control / 13 Water-Deficit')
assert classify(.49, .5) == 'Control' and classify(.5, .5) == 'Water-Deficit' and classify(.51, .5) == 'Water-Deficit'
print('PASS: classification threshold boundary')
assert (df.stress_probability.map(lambda x: classify(x, .1)) == 'Water-Deficit').sum() >= 13
print('PASS: lower threshold does not reduce stressed count')
assert df.latitude.between(-90,90).all() and df.longitude.between(-180,180).all()
print('PASS: demonstration coordinates in valid bounds')
assert df.timestamp.is_monotonic_decreasing
print('PASS: demonstration timestamps descending')
