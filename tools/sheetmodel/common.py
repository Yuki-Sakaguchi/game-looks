# 確かめる 道具の 共通の 所: モデルの 設定（sheetmodel.json）を 読む、調整室を 撮る、字の 書体。
import json, os, subprocess
from PIL import Image, ImageFont

HERE = os.path.dirname(os.path.abspath(__file__)); REPO = os.path.abspath(os.path.join(HERE, '..', '..'))
OUT = os.path.join(REPO, 'tools', 'out')


class Model:
    """モデルの フォルダ（sheetmodel.json の ある所。リポジトリの 直下からの 道でも よい）"""
    def __init__(self, d):
        self.dir = os.path.abspath(d if os.path.isabs(d) else os.path.join(REPO, d))
        self.cfg = json.load(open(os.path.join(self.dir, 'sheetmodel.json')))
        self.rel = os.path.relpath(self.dir, REPO).replace(os.sep, '/')
        self.out = self.cfg.get('out', 'model')
        self.sheet = os.path.join(self.dir, self.cfg['sheet'])
        lab = self.cfg.get('lab', 'lab.html')   # 撮るのは 道具用の 確かめる ページ。ほかの 名前（見本の 主人公の hero-lab.html）なら その ページ
        self.lab = f'tools/sheetmodel/check.html?dir={self.rel}&' if lab == 'lab.html' else f'{self.rel}/{lab}?'
        self.build = os.path.join(self.dir, self.cfg.get('build', 'build.py'))
        self.files = [self.out + '.json', self.out + '.png']   # 作りスクリプトが 書く 物（--before で 入れかえる）


def shot(m, q, out, size='1344x1512'):
    """確かめる ページを ?q で 開いて 1 枚 撮る"""
    r = subprocess.run(['node', 'tools/cap.mjs', 'shot', m.lab + q, out, size], cwd=REPO, capture_output=True, text=True)
    if r.returncode: raise SystemExit(r.stdout + r.stderr)
    errs = [l for l in r.stdout.splitlines() if 'エラー' in l and 'エラー 0' not in l]
    if errs: print('\n'.join(errs))
    return Image.open(out).convert('RGB')


def font(sz):
    for f in ('/usr/share/fonts/truetype/wqy/wqy-zenhei.ttc', '/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc', '/System/Library/Fonts/ヒラギノ角ゴシック W3.ttc'):
        if os.path.exists(f): return ImageFont.truetype(f, sz)
    return ImageFont.load_default()


class Before:
    """with Before(m, 'HEAD'): の 中だけ、モデルの 書き出した 物を その 版に 入れかえる（かならず もどす）"""
    def __init__(self, m, ref): self.m, self.ref, self.keep = m, ref, {}
    def __enter__(self):
        import tempfile, shutil
        self.tmp = tempfile.mkdtemp()
        for f in self.m.files:
            p = os.path.join(self.m.dir, f); k = os.path.join(self.tmp, f); shutil.copy(p, k); self.keep[p] = k
            data = subprocess.run(['git', 'show', f'{self.ref}:{self.m.rel}/{f}'], cwd=REPO, capture_output=True, check=True).stdout
            open(p, 'wb').write(data)
        return self
    def __exit__(self, *a):
        import shutil
        for p, k in self.keep.items(): shutil.copy(k, p)
        shutil.rmtree(self.tmp)
