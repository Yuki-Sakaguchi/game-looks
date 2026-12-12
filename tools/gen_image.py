# 画像生成 AI（Nano Banana 3）で 絵を 1 枚作る。ゲーム画面の 見本や、モデルの もとにする 3 面図を 作るときに使う。
#   python3 tools/gen_image.py 出力.png プロンプト.txt [参考の絵.png ...] [--ar 16:9]
#   鍵は 環境変数 GEMINI_API_KEY から読む（鍵の値を ファイル・コミット・会話に 書かない）。
#   参考の絵を つけると「この絵の 主人公を 3 面図に」のように 頼める。--ar は 縦横比（1:1・16:9・9:16 など）。
#   ネットワークは generativelanguage.googleapis.com に とどくこと。1 枚 数十秒。
import base64, json, os, sys, urllib.request

MODEL = 'gemini-nano-banana-3'
a = sys.argv[1:]; ar = None
if '--ar' in a: i = a.index('--ar'); ar = a[i + 1]; del a[i:i + 2]
if len(a) < 2: print('使い方: python3 tools/gen_image.py 出力.png プロンプト.txt [参考の絵 ...] [--ar 16:9]'); sys.exit(2)
out, pf, refs = a[0], a[1], a[2:]
key = os.environ.get('GEMINI_API_KEY')
if not key: print('GEMINI_API_KEY が ありません'); sys.exit(2)
mime = lambda p: 'image/jpeg' if p.lower().endswith(('.jpg', '.jpeg')) else 'image/png'
parts = [{'text': open(pf, encoding='utf-8').read()}] + [{'inlineData': {'mimeType': mime(r), 'data': base64.b64encode(open(r, 'rb').read()).decode()}} for r in refs]
cfg = {'responseModalities': ['IMAGE']}
if ar: cfg['imageConfig'] = {'aspectRatio': ar}
req = urllib.request.Request(f'https://generativelanguage.googleapis.com/v1beta/models/{MODEL}:generateContent',
                             data=json.dumps({'contents': [{'parts': parts}], 'generationConfig': cfg}).encode(),
                             headers={'x-goog-api-key': key, 'Content-Type': 'application/json'})
d = json.load(urllib.request.urlopen(req, timeout=300))
for p in d.get('candidates', [{}])[0].get('content', {}).get('parts', []):
    if 'inlineData' in p:
        open(out, 'wb').write(base64.b64decode(p['inlineData']['data'])); print('絵:', out); break
else:
    print('絵が 返らなかった:', json.dumps(d, ensure_ascii=False)[:800]); sys.exit(1)
