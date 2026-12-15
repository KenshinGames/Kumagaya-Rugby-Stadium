# 進み具合

新しいセッションは、このファイルと `docs/` を読めば続けられる。進め方はスキル `blender-real-building`。

## 今の段階

段階 0〜7 と、段階 9 の 1 回目(参考写真 4 枚との比較)まで。

## 終わったこと

- 段階 1: 資料([docs/reference.md](docs/reference.md))。写真 4 枚のカメラを芝のラインとポストから解いた(1〜4 画素)。
- 段階 2〜3: グラウンド、四方のスタンドの断面、メインの上、記者席。真上から空中写真に重ねた(out/stage3/map_overlay.jpg)。
- 段階 4〜6: 屋根、座席(23,058 席)、出入口、映像装置、照明塔 2 基。
- 段階 7: PLATEAU の建物 232 棟、OSM の道路と運動場、木 819 本、メインの裏の外観。

## 流し方

```
./run.sh build                                   # build/kumagaya.blend を作り直す(5 秒)
OUT=out/check ./run.sh check broadcast,aerial day
blender -b build/kumagaya.blend -P scripts/compare.py -- --blend   # docs/compare/
./run.sh stills                                  # 4K 昼夜 × 5 角度
```

## 次にやること

docs/remaining.md の違いを大きい順に直し、4K の静止画を描く。
