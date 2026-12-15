# 進み具合

新しいセッションは、このファイルと `docs/` を読めば続けられる。進め方はスキル `blender-real-building`。

## 今の段階

2 回目の直しまで(2026-12-15)。4K の静止画(out/final/、5 角度 × 昼夜)と比較 5 枚(docs/compare/)。一周の動画はまだ。

## 終わったこと

- 段階 1: 資料([docs/reference.md](docs/reference.md))。写真 4 枚のカメラを芝のラインとポストから解いた(1〜4 画素)。
- 段階 2〜3: グラウンド、四方のスタンドの断面、メインの上、記者席。真上から空中写真に重ねた(out/stage3/map_overlay.jpg)。
- 段階 4〜6: 屋根、座席(23,140 席、SAITAMA / KUMAGAYA の文字)、出入口(W1〜W10、E1〜E6)、ベンチ、映像装置、照明塔 2 基。
- 段階 8〜9: 夜の明かり(照明塔・キャットウォーク・ラウンジ)、比較 4 枚の 1 回目の直し(メイン下段の出入口と通路、ラウンジ、記者席、席の幅)。
- 段階 7: PLATEAU の建物 232 棟、OSM の道路と運動場、空中写真の木、メインの裏の外観。
- 2 回目の直し(本人の感想「KUMAGAYA の文字が見えにくい、映像装置の位置がずれて見える、外装をもっと」):
  - 席の文字: 2025-08-16 の写真を原寸で数え直し、1 文字 = 縦通路の間の 1 ブロック、文字のまわりは青と紺だけ。縦通路を 6.33 m おきに直し、出入口の箱をブロックの真ん中へ。
  - 映像装置: 位置は空中写真と比較 01・02 で確かめ直して合っていた(動かしていない)。面が白っぽく、後ろの木が高すぎたのが原因とみて、面を暗い映像の色に、木を 7〜12.5 m に。
  - 外装: 北・南スタンドの裏(帯・柱・通路・扉・鉄の階段・番号 S2〜S6)、南東・北東の角の帯、南の大階段とチケット売り場、メインの妻壁の下の縁の斜めの形と白い縁、メインの裏の外階段と縦じまの板、南の広場(黒いアスファルト、赤い花の植え込み)。
  - 比較 05(2025-08-16 の写真、tools/cams/k25.json)を足した。

## 流し方

```
./run.sh build                                   # build/kumagaya.blend を作り直す(5 秒)
OUT=out/check ./run.sh check broadcast,aerial day
OUT=out/check ./run.sh check exterior_south,exterior_se,exterior_main_close,corner_se day   # 外観の確認
blender -b build/kumagaya.blend -P scripts/compare.py -- --blend   # docs/compare/
./run.sh stills                                  # 4K 昼夜 × 5 角度
```

## 次にやること

docs/remaining.md の違いを大きい順に直す。一周の動画(`ORBIT_ARGS="--frames 0,225,450,675" ./run.sh video` で試してから)。GitHub: https://github.com/KenshinGames/Kumagaya-Rugby-Stadium(公開)。
