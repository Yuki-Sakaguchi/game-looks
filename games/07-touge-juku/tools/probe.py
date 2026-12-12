# 3 面図の 1 点に いちばん手前で うつる 面を しらべる（色が おかしい所の もとを さがす）。
#   python3 games/07-touge-juku/tools/probe.py front,212,125 left,703,132
#   向きは front・back・left（横の絵。右横は left の絵を うらがえして使う）。x, y は 3 面図の 画素。
#   出す物: 部品と 面の番号、面の種類（hair＝髪の殻・とげ、under＝髪の うら、skin/other）、使った絵の向き（0 正面 1 うしろ 2 左 3 右、+4 は 1 色）、
#   向きごとの 点数、面の 3 つの点（X 左+、Y うしろ+、Z 上。単位は 3 面図の 画素）。
# hero_build.py を まるごと 走らせるので 20 秒ほど かかり、hero.json と hero.png も 書きなおす（同じ物になる）。
import os, sys, runpy
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__))
pts = [tuple(s.split(',')) for s in sys.argv[1:]]
if not pts: print(__doc__ or 'python3 probe.py front,x,y ...'); sys.exit(2)
sys.argv = ['hero_build.py']
ns = runpy.run_path(os.path.join(HERE, 'hero_build.py'))
ALL, ZB, PARTS, dbg, CAND = ns['ALL'], ns['ZB'], ns['PARTS'], ns['dbg'], ns['CAND']
for vn, x, y in pts:
    gi = ZB[vn][int(y), int(x)]
    if gi < 0: print(vn, x, y, 'なにも うつらない'); continue
    nm, fi = ALL[gi]; P = PARTS[nm]
    kind = 'under' if fi in P.get('under', ()) else 'hair' if fi in P.get('hair', ()) else 'skin/other'
    V = np.array(P['v'])[P['f'][fi]]
    print(vn, x, y, '→', nm, fi, kind, '向き', dbg[(nm, fi)], '点数', {k: round(float(v[0]), 3) for k, v in CAND[(nm, fi)].items()}, '点', V.round(0).tolist())
