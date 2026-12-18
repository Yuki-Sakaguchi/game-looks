# 3 面図の 1 点に いちばん手前で うつる 面を しらべる（色が おかしい所の もとを さがす）。
#   python3 tools/sheetmodel/probe.py --model games/07-touge-juku front,212,125 left,703,132
#   向きは front・back・left（横の絵。右横は left の絵を うらがえして使う）。x, y は 3 面図の 画素。
#   出す物: 部品と 面の番号、面の種類（hair＝髪の殻・とげ、under＝髪の うら、other）、使った絵の向き（0 正面 1 うしろ 2 左 3 右、+4 は 1 色）、
#   向きごとの 点数、面の 3 つの点（X 左+、Y うしろ+、Z 上。単位は 3 面図の 画素）。
# 作りスクリプトを まるごと 走らせるので しばらく かかり、書き出す 物も 書きなおす（同じ物になる）。
import os, sys, runpy
import numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common import Model
args = sys.argv[1:]
if '--model' not in args: print('使い方: python3 tools/sheetmodel/probe.py --model <フォルダ> front,x,y ...'); sys.exit(2)
i = args.index('--model'); m = Model(args[i + 1]); pts = [tuple(s.split(',')) for s in args[:i] + args[i + 2:]]
sys.argv = [m.build]; runpy.run_path(m.build)
import sheetlib
R = sheetlib.LAST[0]; PARTS = sheetlib.PARTS
for vn, x, y in pts:
    gi = R.ZB[vn][int(y), int(x)]
    if gi < 0: print(vn, x, y, 'なにも うつらない'); continue
    nm, fi = R.ALL[gi]; P = PARTS[nm]
    kind = 'under' if fi in P.get('under', ()) else 'hair' if fi in P.get('hair', ()) else 'other'
    V = np.array(P['v'])[P['f'][fi]]
    print(vn, x, y, '→', nm, fi, kind, '向き', R.dbg[(nm, fi)], '点数', {k: round(float(v[0]), 3) for k, v in R.CAND[(nm, fi)].items()}, '点', V.round(0).tolist())
