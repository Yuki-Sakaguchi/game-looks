# 3 面図の絵から、色の見分け（はだ・かみ の色）と、顔・かみ の所（マスク）を作る。
# turn_shape.py（かみの形を かみの所だけから はかる）と turn_paint.py（絵を うつす）の両方で使う。
# 絵の中の位置（正面の中心 x=246、うしろ 1025.5、横 650、地面 y=781、目と まゆの箱）は、持ち主の 3 面図（主人公）に合わせて はかった物。
import numpy as np
from PIL import Image, ImageDraw

def hsv(img):
    r, g, b = img[..., 0] / 255, img[..., 1] / 255, img[..., 2] / 255
    mx = np.maximum(np.maximum(r, g), b); mn = np.minimum(np.minimum(r, g), b); d = mx - mn; h = np.zeros_like(mx); m = d > 1e-6
    rr = m & (mx == r); gg = m & (mx == g) & ~rr; bb = m & ~rr & ~gg
    h[rr] = (60 * (g - b)[rr] / d[rr]) % 360; h[gg] = 60 * (b - r)[gg] / d[gg] + 120; h[bb] = 60 * (r - g)[bb] / d[bb] + 240
    return h, np.where(mx > 0, d / np.maximum(mx, 1e-6), 0), mx
def grow(m, r):   # 上下左右に r 画素 ふくらませる
    out = m.copy()
    for _ in range(r):
        o = out.copy(); o[1:] |= out[:-1]; o[:-1] |= out[1:]; o[:, 1:] |= out[:, :-1]; o[:, :-1] |= out[:, 1:]; out = o
    return out
def erode(m, r):  # r 画素 けずる
    return ~grow(~m, r)
def big_parts(mask, nmin):
    """つながった かたまり（上下左右）のうち、nmin 画素 以上の物だけ"""
    lab = np.zeros(mask.shape, np.int32); out = np.zeros(mask.shape, bool); cur = 0; h, w = mask.shape
    for y0, x0 in zip(*np.nonzero(mask)):
        if lab[y0, x0]: continue
        cur += 1; lab[y0, x0] = cur; st = [(y0, x0)]; got = []
        while st:
            y, x = st.pop(); got.append((y, x))
            for yy, xx in ((y + 1, x), (y - 1, x), (y, x + 1), (y, x - 1)):
                if 0 <= yy < h and 0 <= xx < w and mask[yy, xx] and not lab[yy, xx]: lab[yy, xx] = cur; st.append((yy, xx))
        if len(got) >= nmin:
            g = np.array(got); out[g[:, 0], g[:, 1]] = True
    return out

def make(img, FG):
    """img: RGB（float）の絵。FG: 向き（'f' 正面・'s' 横・'b' うしろ）ごとの りんかく。→ 見分けの辞書
    FACE: 顔（はだ と、はだに かこまれた 目・まゆ・口）。HM: かみ（頭の高さで 顔でない所）。
    HMC: かみの色と そのそばの こい線だけ（顔の りんかくの線を ふくまない。かみの形を はかるのに使う）"""
    H, W = img.shape[:2]
    YY, XX = np.mgrid[0:H, 0:W]; ZZ = 781 - YY
    VIEWX = {'f': XX - 246, 'b': 1025.5 - XX, 's': XX - 650}   # 絵の横の位置 → 体の X（正面・うしろ）か Y（横）
    HUE, SAT, VAL = hsv(img); LUM = img @ np.array([0.299, 0.587, 0.114], np.float32)
    SKIN = ((HUE <= 41) | (HUE >= 345)) & (SAT >= .1) & (SAT <= .5) & (VAL >= .55)
    HAIRISH = (HUE >= 30) & (HUE <= 64) & (SAT >= .25) & (VAL >= .2) & ~SKIN
    SKINLIKE = ((HUE <= 28) | (HUE >= 340)) & (SAT >= .15) & (VAL >= .25)   # はだの色（かげの はだ・耳も。かみの 金は 色あいが 32〜44 で 分かれる）
    DARK = VAL < .3
    def box(x0, y0, x1, y1):
        m = np.zeros((H, W), bool); m[y0:y1, x0:x1] = True; return m
    FEAT = {'f': box(196, 168, 236, 214) | box(254, 168, 298, 214), 's': box(580, 168, 620, 216), 'b': np.zeros((H, W), bool)}   # 目と まゆ
    def face_region(view):
        zone = FG[view] & (ZZ >= 505)
        pink = SKIN & ((HUE <= 20) | (HUE >= 340)) & (SAT >= .15)
        sk = big_parts(SKIN & zone, 120) | big_parts(pink & zone, 12)   # かみの中の はだ色っぽい点は のぞく（顔と、赤みのある耳だけ）
        xs = np.where(zone.any(0))[0]; ys = np.where(zone.any(1))[0]
        if len(xs) == 0: return sk
        x0, x1, y0, y1 = xs[0] - 2, xs[-1] + 3, ys[0] - 2, ys[-1] + 3
        im = Image.fromarray((sk[y0:y1, x0:x1] * 255).astype(np.uint8)).copy(); ImageDraw.floodfill(im, (0, 0), 128)
        holes = np.zeros((H, W), bool); holes[y0:y1, x0:x1] = np.array(im) == 0
        return (sk | holes | FEAT[view]) & FG[view]
    FACE = {v: face_region(v) for v in 'fsb'}
    def hair_mask(view):   # 頭の高さで 顔でない所。Z 520 より下は かみの色と そのそばの こい線だけ
        hx = np.abs(VIEWX[view]) <= 135 if view != 's' else (VIEWX[view] >= -125) & (VIEWX[view] <= 140)
        up = FG[view] & hx & (ZZ >= 520) & ~FACE[view]
        low = FG[view] & hx & (ZZ >= 495) & (ZZ < 520) & ~FACE[view] & (HAIRISH | (DARK & grow(HAIRISH, 3)))
        return up | low
    HM = {v: hair_mask(v) for v in 'fsb'}
    HMC = {v: HM[v] & grow(big_parts(HAIRISH & HM[v], 200), 3) for v in 'fsb'}   # かみの色の 大きな かたまり（あごの線などの 小さな点は のぞく）
    return dict(H=H, W=W, XX=XX, YY=YY, ZZ=ZZ, VIEWX=VIEWX, HUE=HUE, SAT=SAT, VAL=VAL, LUM=LUM, SKIN=SKIN, HAIRISH=HAIRISH, DARK=DARK, SKINLIKE=SKINLIKE,
                FACE=FACE, HM=HM, HMC=HMC, box=box)
