# ゲームのルック試作

ゲームの 1 場面を、ある決まった絵の作り方（ルック）で見せる小さな HTML の試作集です。ビルドはなく、1 案が HTML 1 枚です。

## 作業の前に読む物

- `README.md` ─ リポジトリの作り、作りの決まり、ルックを足すときにやること。
- `docs/taste.md` ─ 持ち主の好みの記録。**絵を作る・直す前に必ず読む。**
- `docs/prompts.md` ─ 頼み方のひな形（何を頼まれているかの手がかりにもなる）。
- `docs/routines.md` ─ 夜に回している作業の全体と、ルーティンにしない物（持ち主と直接やりとりする物）。
- `docs/feedback.md` ─ 感想の受け取り方。

## 絵を作るときのテイスト

持ち主が気に入っているのは、次の 2 つです。新しい場面やゲームの絵は、どちらかで作ります。どちらか書かれていないときは、たずねてください。

| テイスト | 部品集 | スキル |
|---|---|---|
| A「こまかいローポリ」 | `game-looks-7/model.js` | `.claude/skills/look-lowpoly/` |
| B「描きこんだテクスチャとブラウン管」 | `game-looks-7/retro.js` | `.claude/skills/look-retro-crt/` |

参考の絵（3 面図・ゲーム画面）と同じ見た目の **ローポリの人やキャラクターのモデル** を作る・直すときは、`.claude/skills/lowpoly-model/` を読み、その手順で作る。道具とひな形は `tools/sheetmodel/` にあり、新しい人は `new.py` で始める。顔と髪は、テクスチャではなく 絵の陰影の面の切りかわりから形を組み、白一色で確かめる（持ち主に「ここまで顔のバランスが取れたのは初めて」と言われた作り方）。進め方は、3 面図が無ければ作って 3 面図の段階で確認を取り、3 面図が決まったら 承認を待たずに最後まで作って、スクショと 試験場（調整室）を開くコマンド・URL を付けて報告する（くわしくはスキルの「進め方」と「7. 報告する」）。

人の **表情**（目・まゆ・口を 動かす、まばたき、口ぱく、会話の 文ごとの 顔）と 会話の カメラは、`.claude/skills/lowpoly-model/reference/expressions.md` を読む。ふつうの 顔は もとの テクスチャと 1 ピクセルも 変えない（持ち主が「今の 目・まゆ・口を 動かす」を えらんだ）。

人やキャラクターの **動き（走る・歩く・跳ぶ など）** を作る・直すときは、`.claude/skills/natural-motion/` を読み、その手順で作る。sin の式でふるのではなく、名前の付く形（キーの姿勢）から組み、腰の高さは地面についた足から決める（持ち主に「不自然」と言われた走りを、この作り方で直して OK をもらった）。3 面図から作った人の 動きは `models/common/rig.js` で 共通。新しい人は 共通の「きほん」のまま 追加し、身長や 性格で 変えるときだけ `models/motions.json` に ちがう所を 書く（`reference/tuning.md`）。

## いつも守ること

- **人・家・木を箱（`BoxGeometry`）の組み合わせで作らない。** 部品集の物を使う（第 6 集はこれで「マイクラに似過ぎ」と言われた）。
- **絵は自分の目で見てから「できた」と言う。** `node tools/cap.mjs check <ページ>` で撮り、`tools/out/` の絵を見る。エラーが出ないことと、良い絵であることは別。
- **確かめていないことを、確かめたと書かない。** この環境では実機のスマホの速さは測れない。
- **数より質。** 多く頼まれたときも、まず 1 つ仕上げて絵を確かめてから広げる。
- **共通の部品を変えたら、それを使う全ページを確かめる。**
- コメントと文言は日本語。コミットのメッセージも日本語で、1 行めに「何を足したか」、本文に「どう描いたか」。
- 既存のゲームや作品の名前・キャラクター・画面は写さない。商品名も書かない。ただし、2026-12-20 まで シナリオの CI が作っていたパッケージ画像（`scenarios/<日付>/*.png`）に描かれた機種名やメーカー名は、イメージなので構わない（2026-12-14 に持ち主が確認）。
- 持ち主の感想は `docs/feedback.md` の決まりで受け取る。`docs/taste.md` に足すのは、その 1 つを越えて これからも当てはまる言葉だけで、1 行のルールにして 持ち主に見せてから足す（推測は足さない。どう直したかの記録は書かない）。

## 道具

```bash
node tools/cap.mjs check game-looks-7/01-hill-village-walk.html                     # エラーを数え、tools/out/ に絵を出す
node tools/cap.mjs gif game-looks-7/01-hill-village-walk.html game-looks-7/thumbs/01.gif   # サムネイルを作る
node tools/cap.mjs shot "games/07-touge-juku/hero-lab.html?ui=0&focus=head" tools/out/a.png 480x480   # 1 枚だけ撮る（大きさは 幅x高さ）
node tools/play_video.mjs "games/07-touge-juku/index.html?step=0&at=.1,0,180" tools/out/touge-play.mp4 games/07-touge-juku/video.json   # 台本どおりに 自動で 遊ばせて 動画（MP4）に する
python3 tools/gen_image.py tools/out/a.png prompt.txt [参考の絵.png] --ar 16:9   # 画像生成 AI で絵を作る（鍵は GEMINI_API_KEY。値は書かない）
python3 tools/sheetmodel/new.py games/08-xxx/npc1 --sheet 3面図.png --name 名前 --out npc1   # 3 面図から 新しい人の フォルダを作る（手順は lowpoly-model スキル）
python3 tools/sheetmodel/compare.py --model games/07-touge-juku --region head --before HEAD   # 3 面図・前・今・白一色を 並べた絵
node tools/motion.mjs gait games/07-touge-juku/hero-lab.html --move 1   # 動きを 数で 見る（腰・足の うら・頭・手の 1 周。足が すべらない 進む 速さ）
node tools/motion.mjs idle games/07-touge-juku/hero-lab.html --secs 60   # 立ち（待機）を 時間で 動かし、足の すべり・うき・ひざ・頭の 向きを 数で 見る
node tools/motion.mjs video "games/07-touge-juku/hero-lab.html?ui=0&move=1&yaw=-1.57" tools/out/run.mp4 --slow 2   # 1/2 の 速さで 撮る（stack で 前と 後を 並べる）
node tools/motion.mjs video "games/07-touge-juku/hero-lab.html?ui=0&focus=head&move=0&face=cycle&yaw=.3" tools/out/face.mp4 --secs 31.2 --size 480x480   # 表情を 順に かえて 撮る（?v=faces で 全部 ならべる）
node tools/cap.mjs check "models/lab.html?m=kamen-tabibito&demo=1"   # 調整室（m は models/list.json の id。一覧は models/index.html）。?play=1 で 操作、?tune=1 で 動きの 調整、?demo=1 で 自動で 歩く・走る・跳ぶ
node tools/cap.mjs shot "tools/sheetmodel/check.html?dir=models/kamen-tabibito&v=sheet&ui=0" tools/out/a.png 1344x1512   # モデルを 作る とき 自分で 確かめる ページ（3 面図ならべ・白一色・寄り・コマ）
python3 tools/screen_compare.py "games/07-touge-juku/town.html?ui=0" games/07-touge-juku/ref/screen.png --box 560,360,1120,700   # 生成した絵と 同じ大きさで撮り、並べる・線を重ねる・一部を拡大する
```

three.js の CDN に届かない環境では、先に `npm i --prefix tools three@0.160.0` を 1 回走らせます。使い方は `tools/cap.mjs` の先頭にあります。
