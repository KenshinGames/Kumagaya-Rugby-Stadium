# Kumagaya-Rugby-Stadium

熊谷ラグビー場(埼玉県熊谷市、熊谷スポーツ文化公園の中。1991 年開場、2018 年にワールドカップ 2019 向けに改修)を、Blender 5.3 の Python スクリプトだけで再現する個人作品。

![メインスタンドの席から、バックスタンドの文字と映像装置を望む(朝)](docs/images/from_main_day.jpg)
![メインスタンドを望む、中継の角度(昼)](docs/images/broadcast_day.jpg)
![メインスタンドの裏を南東から(朝)](docs/images/exterior_main_day.jpg)
![空から見た全体(夜)](docs/images/aerial_night.jpg)
![バックスタンドの裏(夜。外の明かりの明るさは推定)](docs/images/exterior_west_night.jpg)

- 今の段階と続け方: [PROGRESS.md](PROGRESS.md)
- 寸法の出どころ(公式・実測・推定): [docs/reference.md](docs/reference.md)
- 計画とファイル構成: [docs/plan.md](docs/plan.md)
- 参考写真との比較: [docs/compare/](docs/compare/)
- 残っている違いと、作っていないもの: [docs/remaining.md](docs/remaining.md)

```
./run.sh build                       # build/kumagaya.blend を作る
./run.sh check aerial,broadcast day  # 確認用に描く(out/check/)
./run.sh stills                      # 6 つの角度 × 昼夜を 3840x2160 で(out/final/)
caffeinate -i ./run.sh video         # 空から一周する動画 30 秒(out/kumagaya_orbit.mp4)。止まっても続きから描ける
scripts/short_render.sh 30               # 縦のショート動画(34 秒)のコマ。止まっても続きから描ける
python3 scripts/short_assemble.py        # コマに文字と音楽を重ねて out/kumagaya_short.mp4 に
./run.sh compare                     # 参考写真と並べた画像(docs/compare/)
```

寸法は [config/dimensions.json](config/dimensions.json) にまとめてあり、形はすべてそこから計算する。
公式の寸法はほとんど出ていないため、参考写真 21 枚のカメラを芝のライン・ゴールポスト・建物の角から解き(15 枚はまとめて。[tools/bundle.py](tools/bundle.py))、各部の高さを写真から測った。

周りのデータの出どころ:

- 建物: 国土交通省 PLATEAU(熊谷市、LOD2)の 3D 都市モデル → [config/plateau_buildings.json](config/plateau_buildings.json)
- 道路・運動場・池: © OpenStreetMap contributors(ODbL) → [config/surroundings.json](config/surroundings.json)
- 木の位置: 国土地理院の空中写真(地理院タイル)から読み取った([tools/aerial_trees.py](tools/aerial_trees.py) → config/surroundings.json の trees_aerial)

参考写真は Wikimedia Commons のもの。比較画像(docs/compare/)は元の写真のライセンスに従う(CC BY-SA の写真を含むものは CC BY-SA 4.0)。
ピッチの周りの広告は、実在の企業のものなので入れていない。
