# 3 面図から 新しい人の フォルダを 作る。寸法と 関節を 絵から おしはかって sheetmodel.json に 書き、たしかめの 絵を 出す。
#   python3 tools/sheetmodel/new.py games/08-xxx/npc1 --sheet 3面図.png --name 宿の娘 --out npc1
#       → フォルダに ref/<絵>・sheetmodel.json・build.py・lab.html（tools/sheetmodel/template の 写し）。モデル一覧（models/list.json）にも 足す。動きは 共通の きほん（models/common/rig.js）
#       → tools/out/<out>-setup.png（3 面図に 地面・頭の上・中心の列・切る 所・関節を 重ねた 絵）
#   python3 tools/sheetmodel/new.py games/08-xxx/npc1      → sheetmodel.json を 手で 直した あと、たしかめの 絵だけ 描き直す
#   --order front,side,back   … 3 面図の 左から ならぶ 向き（ちがうとき）。side は 人の 左横（顔が 絵の 左を 向く）で ある こと
#   --force                   … ある ファイルを 上書きする
# おしはかった 数は 見当。かならず setup の 絵を 見て、ずれた 所は zoom.py で 読んで sheetmodel.json を 直す（SKILL.md の 手順 1）。
import argparse, json, os, shutil, sys
import numpy as np
from PIL import Image, ImageDraw
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common import REPO, OUT, font

ap = argparse.ArgumentParser()
ap.add_argument('dir'); ap.add_argument('--sheet'); ap.add_argument('--name', default='新しい人'); ap.add_argument('--out', default='model')
ap.add_argument('--order', default='front,side,back'); ap.add_argument('--force', action='store_true')
a = ap.parse_args()
D = os.path.abspath(a.dir if os.path.isabs(a.dir) else os.path.join(REPO, a.dir))
TPL = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'template')


def runs(row, lo, hi):
    out, x = [], lo
    while x < hi:
        if row[x]:
            s = x
            while x < hi and row[x]: x += 1
            out.append((s, x - 1))
        else: x += 1
    return out


def guess(img):
    """3 面図の 絵から 寸法と 関節を おしはかる"""
    IH, IW = img.shape[:2]; FG = (255 - img.astype(int)).max(-1) > 22
    col = FG.sum(0) > 2; cl, x = [], 0                      # 前景の ある 列の かたまり（人ごと）
    while x < IW:
        if col[x]:
            s = x
            while x < IW and (col[x] or col[x:x + 8].any()): x += 1
            cl.append((s, x - 1))
        else: x += 1
    cl = sorted(sorted(cl, key=lambda c: c[0] - c[1])[:3])
    if len(cl) < 3: raise SystemExit(f'人が 3 人 見つからない（列の かたまり {cl}）。背景が 白で ない 絵は 先に 白く する')
    names = a.order.split(','); V = dict(zip(names, cl))
    gaps = [0] + [(cl[i][1] + cl[i + 1][0]) // 2 for i in range(2)] + [IW]
    viewx = {n: [max(gaps[i], cl[i][0] - 12), min(gaps[i + 1], cl[i][1] + 12)] for i, n in enumerate(names)}
    def rows_of(n): r = np.where(FG[:, V[n][0]:V[n][1] + 1].sum(1) > 2)[0]; return int(r[0]), int(r[-1])
    top, ground = rows_of('front'); ground += 1; Hh = ground - top
    def sym(n):   # 左右 うつしで いちばん 重なる 列
        x0, x1 = V[n]; m = FG[top:ground, x0:x1 + 1]; best = (-1, 0)
        for c in range(m.shape[1] // 4, 3 * m.shape[1] // 4):
            w = min(c, m.shape[1] - 1 - c); L = m[:, c - w:c + 1]; R = m[:, c:c + w + 1][:, ::-1]
            sc = (L & R).sum() / max(1, (L | R).sum()); best = max(best, (sc, c))
        return x0 + best[1]
    cxf, cxb = sym('front'), sym('back')
    sx0, sx1 = viewx['side']; mids = []
    for y in range(int(top + .80 * Hh), int(top + .90 * Hh)):
        r = runs(FG[y], sx0, sx1)
        if r: mids.append((r[0][0] + r[-1][1]) / 2)
    cxs = int(round(np.median(mids))) if mids else (V['side'][0] + V['side'][1]) // 2
    fx0, fx1 = viewx['front']
    def span(y):
        for r in runs(FG[int(y)], fx0, fx1):
            if r[0] <= cxf <= r[1]: return r
        return (cxf, cxf)
    ys = range(int(top + .12 * Hh), int(top + .40 * Hh)); neck = min(ys, key=lambda y: span(y)[1] - span(y)[0])
    y = ground - 3                                             # また: まん中の 列を 下から 上へ。両足の あいだの すき間が ふさがる 行
    while y > neck and FG[y, cxf]: y -= 1
    while y > neck and not FG[y, cxf]: y -= 1
    hip = int(y + 1 - .05 * Hh) if y > neck + .2 * Hh else int(top + .67 * Hh)   # 腰の 関節は またより 少し 上（ズボンの 両足が くっついて いると または 下に 出る）
    knee = int(hip + .5 * (ground - hip))
    def leg(y):
        r = [q for q in runs(FG[int(y)], fx0, cxf) if q[1] >= q[0] + 3]
        if not r: return cxf - .08 * Hh
        q = max(r, key=lambda q: q[1]); return (q[0] + q[1]) / 2
    leg_x = [round(leg(hip + .1 * (ground - hip))), round(leg(knee)), round(leg(ground - .08 * (ground - hip)))]
    below = FG[neck:ground, fx0:cxf]; xs = np.where(below.any(0))[0]; xmin = fx0 + int(xs[0])   # いちばん 外の 列（A 字の 手）
    band = FG[:, xmin:int(xmin + .05 * Hh)]; fy = int(np.where(band.any(1))[0][-1])
    fx = xmin + int(np.where(band[fy])[0].mean())
    wy = int(fy - .105 * Hh); r = runs(FG[wy], fx0, cxf); wr = min(r, key=lambda q: q[0]) if r else (fx - 10, fx + 10)
    sy = int(neck + .27 * (hip - neck)); ey = (sy + wy) // 2
    def outer(y): r = runs(FG[int(y)], fx0, cxf); return r[0][0] if r else xmin
    ar = .032 * Hh
    sh = [int(outer(sy) + ar * 1.1), sy]; wx = int((wr[0] + wr[1]) / 2)
    J = {'neck': int(neck), 'shoulder': sh, 'elbow': [(sh[0] + wx) // 2, ey],   # ひじは 肩と 手首の まん中（外の かたまりで 読むと 手袋の ふちを 拾った）
         'wrist': [wx, wy], 'finger': [fx, fy], 'knee': knee, 'leg_x': leg_x,
         'arm_y': [0, 0, 0, 0], 'arm_r': [round(.038 * Hh), round(.032 * Hh), round(.026 * Hh), round(.02 * Hh)]}
    hw = int(.14 * Hh); hb = int(neck + .02 * Hh)
    cxv = {'front': cxf, 'side': cxs, 'back': cxb}
    regions = {'head': [[cxv[n] - hw, max(0, top - 10), cxv[n] + hw, hb] for n in ('front', 'side', 'back')],
               'body': [[viewx[n][0], max(0, top - 20), viewx[n][1], min(IH, ground + 20)] for n in ('front', 'side', 'back')]}
    return dict(ground=int(ground), top=int(top), cx={'front': int(cxf), 'side': int(cxs), 'back': int(cxb)},
                viewx={n: viewx[n] for n in ('front', 'side', 'back')}, root_y=int(hip), joints=J, regions=regions)


def draw(cfg):
    """3 面図に 寸法と 関節を 重ねた 絵"""
    im = Image.open(os.path.join(D, cfg['sheet'])).convert('RGB'); d = ImageDraw.Draw(im); F = font(14); W, H = im.size
    J = cfg['joints']; cx = cfg['cx']
    for y, lab, c in ((cfg['ground'], '地面 ground', (220, 0, 0)), (cfg['top'], '頭の上 top', (220, 0, 0)), (J['neck'], '首 neck', (0, 90, 220)),
                      (cfg['root_y'], '腰 root_y', (0, 90, 220)), (J['knee'], 'ひざ knee', (0, 90, 220))):
        d.line([(0, y), (W, y)], fill=c, width=1); d.text((4, y - 16), lab, fill=c, font=F)
    for n, (x0, x1) in cfg['viewx'].items():
        d.rectangle([x0, 2, x1, H - 3], outline=(150, 150, 150)); d.line([(cx[n], 0), (cx[n], H)], fill=(0, 160, 0)); d.text((cx[n] + 4, 4), f'cx.{n} {cx[n]}', fill=(0, 130, 0), font=F)
    m = lambda p: (2 * cx['front'] - p[0], p[1])
    arm = [tuple(J[k]) for k in ('shoulder', 'elbow', 'wrist', 'finger')]
    for pts in (arm, [m(p) for p in arm]):
        d.line(pts, fill=(255, 120, 0), width=2)
        for p, k in zip(pts, ('肩', 'ひじ', '手首', '指先')): d.ellipse([p[0] - 4, p[1] - 4, p[0] + 4, p[1] + 4], outline=(255, 120, 0), width=2)
    for p, k in zip(arm, ('肩 shoulder', 'ひじ elbow', '手首 wrist', '指先 finger')): d.text((p[0] + 7, p[1] - 8), k, fill=(200, 80, 0), font=F)
    lx = J['leg_x']; leg = [(lx[0], cfg['root_y']), (lx[1], J['knee']), (lx[2], cfg['ground'])]
    for pts in (leg, [m(p) for p in leg]): d.line(pts, fill=(160, 0, 200), width=2)
    d.text((lx[1] + 6, J['knee'] + 2), '足の まん中 leg_x', fill=(140, 0, 180), font=F)
    os.makedirs(OUT, exist_ok=True); p = os.path.join(OUT, cfg.get('out', 'model') + '-setup.png'); im.save(p); print('たしかめの 絵:', os.path.relpath(p, REPO))


CP = os.path.join(D, 'sheetmodel.json')
if a.sheet:
    if os.path.exists(CP) and not a.force: raise SystemExit(f'{os.path.relpath(CP, REPO)} が もう ある（--force で 上書き）')
    os.makedirs(os.path.join(D, 'ref'), exist_ok=True)
    src = os.path.abspath(a.sheet); dst = os.path.join(D, 'ref', os.path.basename(src))
    if src != dst: shutil.copy(src, dst)
    img = np.array(Image.open(dst).convert('RGB')); g = guess(img)
    cfg = {'name': a.name, 'sheet': 'ref/' + os.path.basename(src), **{k: g[k] for k in ('ground', 'top')}, 'height_m': 1.5,
           'cx': g['cx'], 'viewx': g['viewx'], 'root_y': g['root_y'], 'joints': g['joints'], 'out': a.out, 'build': 'build.py', 'lab': 'lab.html', 'regions': g['regions']}
    with open(CP, 'w') as f:
        f.write('{\n' + ',\n'.join(f'  {json.dumps(k, ensure_ascii=False)}: {json.dumps(v, ensure_ascii=False)}' for k, v in cfg.items()) + '\n}\n')
    for fn in ('build.py', 'lab.html'):
        t = os.path.join(D, fn)
        if os.path.exists(t) and not a.force: print('そのまま:', fn); continue
        shutil.copy(os.path.join(TPL, fn), t)
        if fn == 'lab.html':   # 共通の 調整室（models/common/lab.js）への 道を、この フォルダからの 相対に
            s = open(t).read(); open(t, 'w').write(s.replace('../common/lab.js', os.path.relpath(os.path.join(REPO, 'models/common/lab.js'), D).replace(os.sep, '/')))
    LP = os.path.join(REPO, 'models/list.json'); L = json.load(open(LP)); rel = os.path.relpath(D, REPO).replace(os.sep, '/')   # 一覧に 足す（動きの 設定は 書かない ＝ 共通の きほん）
    if not any(x.get('dir') == rel for x in L):
        ids = {x['id'] for x in L}; base = os.path.basename(D); i = base if base not in ids else rel.replace('/', '-')
        L.append({'id': i, 'name': a.name, 'from': 'モデル集' if rel.startswith('models/') else rel.rsplit('/', 1)[0], 'dir': rel})
        with open(LP, 'w') as f: f.write('[\n' + ',\n'.join('  { ' + ', '.join(f'{json.dumps(k)}: {json.dumps(v, ensure_ascii=False)}' for k, v in x.items()) + ' }' for x in L) + '\n]\n')
        print(f'一覧に 足した: {i}（形が できたら サムネイル: node tools/cap.mjs shot "models/lab.html?m={i}&ui=0&move=0&yaw=.5" models/thumbs/{i}.png 480x360）')
    print('作った:', os.path.relpath(D, REPO)); print(json.dumps({k: cfg[k] for k in ('ground', 'top', 'cx', 'root_y', 'joints')}, ensure_ascii=False))
else:
    cfg = json.load(open(CP))
draw(cfg)
