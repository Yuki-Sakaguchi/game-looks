# 3 面図

## 画像生成 AI で 作る

`python3 tools/gen_image.py 出力.png プロンプト.txt [参考の絵.png] --ar 16:9`。鍵は環境変数 `GEMINI_API_KEY` から読みます。鍵の値は、ファイル・コミット・会話に書きません。見本の 3 面図は、気に入ってもらったゲーム画面（`ref/screen.png`）を参考の絵につけ、次のように頼んで作りました。

```text
Using the hero character from the attached game screenshot (...見た目を具体的に...), create a character model turnaround reference sheet.
Exactly three full-body views side by side, left to right: FRONT view, LEFT SIDE profile view (facing left), BACK view. Same height, feet on the same ground line, evenly spaced, nothing overlapping.
Pose: relaxed A-pose, arms held slightly away from the body so the silhouette of the arms is separate from the torso, legs slightly apart.
Style: exactly the same low-poly 3D model as in the screenshot - faceted flat polygons, about 4.5 heads tall, hand-painted pixel-art texture on the clothes and hair. Orthographic camera, flat even lighting with no cast shadows, plain pure white background.
No text, no labels, no grid, no ground shadow.
```

- うでを体から離した A ポーズにします。うでのりんかくが胴と分かれないと、うでの幅が測れません。
- 影なし・白い背景・正投影にします。背景を切り分けやすく、3 つの向きの高さがそろいます。
- できた図の、地面の行・正面とうしろの中心の列・横の体の軸の列は、`new.py` が おしはかって `sheetmodel.json` に 書きます（下）。

## 寸法と 関節を 決める（`new.py` と `sheetmodel.json`）

`python3 tools/sheetmodel/new.py <フォルダ> --sheet <3面図.png> --name <名前> --out <書き出しの名前>` が、3 面図から 次を おしはかって `sheetmodel.json` に 書き、`tools/out/<out>-setup.png` に 重ねて 描きます。

| 名前 | 何か | おしはかり方 |
|---|---|---|
| `ground`・`top` | 地面の 行・頭の上（髪の とげの 先）の 行 | 正面の 人の 前景の いちばん下・いちばん上 |
| `cx.front`・`cx.back` | 正面・うしろの 体の 中心の 列（X = 0） | 左右 うつしで いちばん 重なる 列 |
| `cx.side` | 横の 体の 軸の 列（Y = 0） | すねの 高さの 前景の まん中 |
| `viewx` | 正面・横・うしろの 絵を 切る 列 | 前景の ある 列の かたまりと、あいだの まん中 |
| `root_y` | 腰（ももの つけ根の 関節）の 行 | まん中の 列を 下から たどり、両足の すき間が ふさがる 行の 背の 5% 上 |
| `joints.neck`・`knee` | 首（頭と 胴の さかい）・ひざの 行 | 頭の 下で いちばん 細い 行・腰と 地面の まん中 |
| `joints.leg_x` | 人の 右足の まん中の 列（腰・ひざ・足首） | その 行の まん中に いちばん 近い 足の かたまり |
| `joints.shoulder`〜`finger` | 肩・ひじ・手首・指先（人の 右＝絵の 左） | いちばん 外の かたまりの 下の 点が 指先、背の 10.5% 上が 手首、ひじは 肩と 手首の まん中 |
| `joints.arm_y` | 肩・ひじ・手首・指先の 前後（Y。+ が うしろ） | おしはからない（0）。横の絵で 読む |
| `joints.arm_r` | うでの 太さ（半分）の 上限 | 背の 3.8%・3.2%・2.6%・2.0% |
| `regions` | `compare.py` で 切りだす 所（head・body） | 中心の 列と 首から。部位を 足すときは ここに 書く |

**おしはかった 数は 見当です。かならず setup の 絵を 見て、ずれた 所は `zoom.py` で 拡大して 読み、`sheetmodel.json` を 手で 直します。** 直したら `python3 tools/sheetmodel/new.py <フォルダ>` で 絵だけ 描き直します。

見本の 3 面図で 試した 結果（2026-12-12）:

- 地面・頭の上・正面と うしろの 中心は 2 px 以内で 当たった（721／42／276／1067。見本は 720／40／275／1068）。
- 横の 中心は 684 で、12 px うしろに ずれた（すねの 前景の まん中で 測るため）。胴の 前はし（x 600）・背中（x 725）・足（x 645〜705）を 読んで 672 に 直した。
- 腰は ズボンの 両足が くっついていて、また を 下に 拾った（542）。背の 5% 上に する 決まりを 足して 508。チュニックの すそと 足の つけ根を 読んで 497 に 直した。
- 肩は 肩かけの 下に かくれて いて、外へ 17 px ずれた（171）。そでが 肩かけの 下から 出る 所を 読んで 188 に 直した。ひじは 手袋の 折り返しの ふちを 拾って 外へ 25 px ずれた（ひじは 肩と 手首の まん中に する 決まりを 足した）。
- 長い スカートの 人（峠の宿場町の おかみ、2026-12-14）では、両足の すき間が スカートの すそで ふさがるので、腰を すそ（620）に 拾い、ひざも 腰と 地面の まん中（670）に なった。スカートに かくれて 線が ないので、主人公と 同じ 割合（指先の 少し下、500）に 置き、ひざは 腰と 地面の まん中（610）に 直した。肩は 七分そでの 中ほど（154,320）を 拾ったので、そでの 上の 角と わきの 下の あいだ（190,265）に 直した。横の 中心は すねの 高さが スカートで、スカートの まん中（681）を 拾った。胴の 前はし・背中と、すそから 見える 足首を 読んで 672 に 直した。
- 服の 下に かくれる 関節（肩・腰）は、絵の 線から 読みます。 マントや 長い すそが ある 人は、腰と 肩の 見当が とくに ずれます。
