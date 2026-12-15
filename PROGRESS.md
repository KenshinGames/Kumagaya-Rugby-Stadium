# 進み具合

新しいセッションは、このファイルと `docs/` を読めば続けられる。進め方はスキル `blender-real-building`。

## 今の段階

3 回目の直しまで(2026-12-15)。4K の静止画(out/final/、5 角度 × 昼夜)と比較 6 枚(docs/compare/)。一周の動画はまだ。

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

- 3 回目の直し(本人の感想「SAITAMA・KUMAGAYA をはっきり読めるように、電光掲示板と外の階段を写真を見比べて丁寧に、改善を止めずに」):
  - 席の文字: 2025-08-16 の写真で段の数を数え直し、文字を大きく(KUMAGAYA 下段 4〜18 段目、SAITAMA 上段 2〜12 段目)。上段の蹴上げを写真 SE2 で測って 0.45 m に。
  - 電光掲示板: 写真 3 枚(LargeScaleVideoScreen_1・2、09)で作り直した箱・時計の板・側面の格子・丸い脚に、写真と同じ組み方の得点表(架空)を映した。位置は合っていたので動かしていない。
  - バックスタンドの裏: 写真 06 から作り直した(開いた裏、帯、6.33 m おきの柱と帯へ上る梁、床 3.2 m の外の通路、GATE の札、石の柱、看板、幅 31 m の大階段、赤い葉の植え込み)。比較 06 を足した(カメラは柱の並びの消失点から手で解いた。tools/cams/p06.json に経緯)。初めは柱を 9.5 m おきと置いてカメラが 35 m 先になり帯が低く見えたが、6.33 m おきで帯の高さとも合った。記者席の前面を Y 71 へ出して下の席を抜き、裏を壁にした。
  - 南東の大階段: PLATEAU の棟の平面に合わせて南へ 23 m に延ばし、デッキをつけた。
  - 看板(架空の会社名)、メインの妻壁の下の縁、メインの裏の縦じまの板。
  - 確認用のカメラ: p06、west_stair、letters、screen_close、screen_left、corner_se。
- 4 回目の直し(続けて改善):
  - バックスタンドの裏の両端の階段(空中写真の形と影から)、看板の文字の向き、W10 の札、段裏の端。
  - バックスタンド: 写真 06 のカメラを解き直し(28 mm、記者席の屋根と柱の根元。柱は 9.5 m おきで 4 画素)、空中写真で席が帯の内側まで続くこと、比較 01・06 の上端から、上段を 12 段から 20 段に(後ろは帯の弧で切る)。最上段の後ろの平らな通路はなくした。外の通路 4.6 m、石の柱 5.4 m おき、大階段の位置と上の段の向き、植え込み、看板(X −20)を写真に合わせた。国土地理院の標高で外の地面がグラウンドより 1.5 m 低いとわかった(模型は平らのまま)。席は 24,525 席。
  - 5 回目: メインの妻壁のガラスを写真 B_03・04 のように暗く。北・南スタンドに前の壁から下の段へ入る口を 3 つずつ(写真 01・02 のカメラから位置を逆算、2 枚で ±0.5 m で一致)。席は 24,189 席。
  - 6 回目: 南東・北東の角を空中写真に合わせて作り直した(前ほど広く、裏の帯は S6 の柱で折れて斜めに回り込む)。席は 24,291 席。比較 03 のカメラを最上段の目の高さへ 0.65 m 上げた(解いた高さは席の中だった)。tools/fitcam.py に焦点距離を固定する fix_lens。
  - 6 回目(続き): 席の色を写真から 1 席ずつ写し取った(tools/trace_seats.py で投影して色を拾い、tools/seat_classify.py で 4 色に分けて data/seat_colors.json。確かめは tools/trace_debug.py で写真に点を打つ)。南の大階段の蹴上げに絵(assets/stair_graphic.png、tools/make_stair_graphic.py)。角度 stair_south を追加。
  - メインの裏: 写真 B_03(東の B グラウンドから)のカメラを帯の両端から解き、並びを読み直した。縦じまの板を 3 枚から 2 枚(X −49〜−31、31〜49)に、真ん中を横長のガラスと暗い開口の外壁に、外階段を両端の 2 つ(どの段も板のほうへ上る)に、看板を南の端へ。比較 07 を足した。確認用のカメラ b03。

## 流し方

```
./run.sh build                                   # build/kumagaya.blend を作り直す(5 秒)
# 席の色を写真から写し直す(席の並びを変えたとき。2〜3 分)
blender -b build/kumagaya.blend -P tools/trace_seats.py && /Applications/Blender.app/Contents/Resources/5.3/python/bin/python3.13 tools/seat_classify.py && ./run.sh build
blender -b --factory-startup -P tools/make_stair_graphic.py   # 大階段の絵を描き直す
OUT=out/check ./run.sh check broadcast,aerial day
OUT=out/check ./run.sh check exterior_south,exterior_se,exterior_main_close,corner_se,exterior_back,west_stair,p06 day   # 外観の確認
OUT=out/check ./run.sh check letters,screen_close,screen_left day   # 席の文字と電光掲示板
blender -b build/kumagaya.blend -P scripts/compare.py -- --blend   # docs/compare/
./run.sh stills                                  # 4K 昼夜 × 5 角度
```

## 次にやること

docs/remaining.md の違いを大きい順に直す。一周の動画(`ORBIT_ARGS="--frames 0,225,450,675" ./run.sh video` で試してから)。GitHub: https://github.com/KenshinGames/Kumagaya-Rugby-Stadium(公開)。
