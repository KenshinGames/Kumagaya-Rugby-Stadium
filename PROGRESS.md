# 進み具合

新しいセッションは、このファイルと `docs/` を読めば続けられる。進め方はスキル `blender-real-building`。

## 今の段階

段階 0〜9 の 1 回目まで(2026-12-15)。4K の静止画(out/final/、5 角度 × 昼夜)と比較 4 枚(docs/compare/)。一周の動画はまだ。

## 終わったこと

- 段階 1: 資料([docs/reference.md](docs/reference.md))。写真 4 枚のカメラを芝のラインとポストから解いた(1〜4 画素)。
- 段階 2〜3: グラウンド、四方のスタンドの断面、メインの上、記者席。真上から空中写真に重ねた(out/stage3/map_overlay.jpg)。
- 段階 4〜6: 屋根、座席(23,235 席、SAITAMA / KUMAGAYA の文字)、出入口(W1〜W10、E1〜E6)、ベンチ、映像装置、照明塔 2 基。
- 段階 8〜9: 夜の明かり(照明塔・キャットウォーク・ラウンジ)、比較 4 枚の 1 回目の直し(メイン下段の出入口と通路、ラウンジ、記者席、席の幅)。
- 段階 7: PLATEAU の建物 232 棟、OSM の道路と運動場、木 819 本、メインの裏の外観。

## 流し方

```
./run.sh build                                   # build/kumagaya.blend を作り直す(5 秒)
OUT=out/check ./run.sh check broadcast,aerial day
blender -b build/kumagaya.blend -P scripts/compare.py -- --blend   # docs/compare/
./run.sh stills                                  # 4K 昼夜 × 5 角度
```

## 次にやること

docs/remaining.md の違いを大きい順に直す。一周の動画(`ORBIT_ARGS="--frames 0,225,450,675" ./run.sh video` で試してから)。GitHub: https://github.com/KenshinGames/Kumagaya-Rugby-Stadium(公開)。
