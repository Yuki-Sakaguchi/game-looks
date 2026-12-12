# 毎日のゲームのシナリオ

毎晩 3 本、ゲームのシナリオと設定をテキストで書いて置く所です。1 日 1 フォルダで、シナリオと画像を同じフォルダにまとめます。

```
scenarios/
  2026-12-12/
    scenario.md   ← その日の 3 本（スケジュールタスクが書く）
    01_ps1.png    ← 1 本めのパッケージの画像（CI が作る）
    02_sfc.png
    03_gbc.png
```

手順は `docs/daily-scenario.md`、一覧は `docs/scenario-log.md`、画像の作り方は `scripts/generate_packages.py` と `.github/workflows/generate-scenario-images.yml`。
