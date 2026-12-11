"""把隔离打开到 2026-09-30，按 v6 冻结加载段装面板，存到 outputs/v7-preflight/panels.pkl（其余 jit_* 读这个文件）。
Owner 2026-12-07 的探索脚本，原样存档；在仓库根目录运行。
"""
import sys, pickle, warnings; warnings.filterwarnings('ignore')
sys.path.insert(0, '.')
from src.v6 import guard
guard.open_official_isolation('2026-09-30', authorized=True)
from src.v6.load import load_panels
p = load_panels()
keep = {k: p[k] for k in ('A', 'A_pub', 'US', 'bond', 'cash', 'amt')}
pickle.dump(keep, open('outputs/v7-preflight/panels.pkl', 'wb'))
A, US = p['A'], p['US']
print(type(A), A.shape, A.index[0], A.index[-1]); print(type(US), US.shape)
fv = A.apply(lambda s: s.first_valid_index())
print(fv.sort_values().to_string())
print(US.apply(lambda s: s.first_valid_index()).to_string())
print(type(p['bond']), p['bond'].head(3), type(p['cash']), p['cash'].head(3))
print(type(p['amt']), getattr(p['amt'], 'shape', None))
