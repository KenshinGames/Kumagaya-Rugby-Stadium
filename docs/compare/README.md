# 参考写真との比較

左が参考写真、右がこのモデルを同じ角度から描いたもの。`./run.sh compare` で作り直せる(`--blend` で写真と半透明に重ねた絵も out/compare/ に出る)。
カメラの位置・向き・焦点距離は、芝のライン・ゴールポスト(高さ 13.6 m)・建物の角を 15 枚の写真で共有して、まとめて最小二乗で解いた(06 と 16 は同じ座標であとから)(tools/bundle.py、平均 1〜4 画素、10 だけ 7 画素)。見つかった違いは [../remaining.md](../remaining.md)。

参考写真はすべて Wikimedia Commons のもので、下の作者とライセンスに従って使っている。
CC BY-SA の写真を含む比較画像は、同じ CC BY-SA 4.0 で公開する。写真は大きさだけを変えている。

| 比較画像 | 参考写真(Wikimedia Commons) | 作者 | ライセンス |
|---|---|---|---|
| [01_south_center.jpg](01_south_center.jpg) | [File:KumagayaRugbyStadium_-_ViewFromSouthStands_1.jpg](https://commons.wikimedia.org/wiki/File:KumagayaRugbyStadium_-_ViewFromSouthStands_1.jpg) | Wakuna99 | CC BY-SA 4.0 |
| [02_south_west.jpg](02_south_west.jpg) | [File:KumagayaRugbyStadium_-_ViewFromSouthStands_2.jpg](https://commons.wikimedia.org/wiki/File:KumagayaRugbyStadium_-_ViewFromSouthStands_2.jpg) | Wakuna99 | CC BY-SA 4.0 |
| [03_south_east.jpg](03_south_east.jpg) | [File:KumagayaRugbyStadium_-_ViewFromSouthEastStands_2.jpg](https://commons.wikimedia.org/wiki/File:KumagayaRugbyStadium_-_ViewFromSouthEastStands_2.jpg) | Wakuna99 | CC BY-SA 4.0 |
| [04_main_from_back.jpg](04_main_from_back.jpg) | [File:Kumagayarugby-01.JPG](https://commons.wikimedia.org/wiki/File:Kumagayarugby-01.JPG) | Waka77 | Public domain |
| [05_main_south_2025.jpg](05_main_south_2025.jpg) | [File:Kumagaya_Rugby_Stadium_16-Aug-2025.jpg](https://commons.wikimedia.org/wiki/File:Kumagaya_Rugby_Stadium_16-Aug-2025.jpg) | Kenkinau | CC BY-SA 4.0 |
| [06_back_outside.jpg](06_back_outside.jpg) | [File:Kumagayarugby-06.JPG](https://commons.wikimedia.org/wiki/File:Kumagayarugby-06.JPG) | Waka77 | Public domain |
| [07_main_back.jpg](07_main_back.jpg) | [File:KumagayaRugbyGround-B_03.jpg](https://commons.wikimedia.org/wiki/File:KumagayaRugbyGround-B_03.jpg) | Wakuna99 | CC BY-SA 4.0 |
| [08_south_back.jpg](08_south_back.jpg) | [File:Kumagayarugby-02.JPG](https://commons.wikimedia.org/wiki/File:Kumagayarugby-02.JPG) | Waka77 | Public domain |
| [09_main_from_southwest.jpg](09_main_from_southwest.jpg) | [File:Kumagayarugby-04.JPG](https://commons.wikimedia.org/wiki/File:Kumagayarugby-04.JPG) | Waka77 | Public domain |
| [10_from_back_corner.jpg](10_from_back_corner.jpg) | [File:Kumagayarugby-07.JPG](https://commons.wikimedia.org/wiki/File:Kumagayarugby-07.JPG) | Waka77 | Public domain |
| [11_press_box.jpg](11_press_box.jpg) | [File:Kumagayarugby-08.JPG](https://commons.wikimedia.org/wiki/File:Kumagayarugby-08.JPG) | Waka77 | Public domain |
| [12_main_from_corner.jpg](12_main_from_corner.jpg) | [File:KumagayaRugbyStadium_EastStands_-_ViewFromSouthEastStands.jpg](https://commons.wikimedia.org/wiki/File:KumagayaRugbyStadium_EastStands_-_ViewFromSouthEastStands.jpg) | Wakuna99 | CC BY-SA 4.0 |
| [13_main_end_outside.jpg](13_main_end_outside.jpg) | [File:Kumagayarugby-03.JPG](https://commons.wikimedia.org/wiki/File:Kumagayarugby-03.JPG) | Waka77 | Public domain |
| [14_west_from_corner.jpg](14_west_from_corner.jpg) | [File:KumagayaRugbyStadium_-_ViewFromSouthEastStands_1.jpg](https://commons.wikimedia.org/wiki/File:KumagayaRugbyStadium_-_ViewFromSouthEastStands_1.jpg) | Wakuna99 | CC BY-SA 4.0 |
| [15_press_box_far.jpg](15_press_box_far.jpg) | [File:KumagayaRugbyStadium_WestStands_-_ViewFromSouthStands.jpg](https://commons.wikimedia.org/wiki/File:KumagayaRugbyStadium_WestStands_-_ViewFromSouthStands.jpg) | Wakuna99 | CC BY-SA 4.0 |
| [16_main_back_close.jpg](16_main_back_close.jpg) | [File:KumagayaRugbyStadium_Facade_01.jpg](https://commons.wikimedia.org/wiki/File:KumagayaRugbyStadium_Facade_01.jpg) | Wakuna99 | CC BY-SA 4.0 |
| [17_south_from_corner.jpg](17_south_from_corner.jpg) | [File:KumagayaRugbyStadium_SouthStands_-_ViewFromSouthEastStands.jpg](https://commons.wikimedia.org/wiki/File:KumagayaRugbyStadium_SouthStands_-_ViewFromSouthEastStands.jpg) | Wakuna99 | CC BY-SA 4.0 |
| [18_b_ground_east.jpg](18_b_ground_east.jpg) | [File:KumagayaRugbyGround-B_06.jpg](https://commons.wikimedia.org/wiki/File:KumagayaRugbyGround-B_06.jpg) | Wakuna99 | CC BY-SA 4.0 |
| [19_b_ground_south.jpg](19_b_ground_south.jpg) | [File:KumagayaRugbyGround-B_02.jpg](https://commons.wikimedia.org/wiki/File:KumagayaRugbyGround-B_02.jpg) | Wakuna99 | CC BY-SA 4.0 |
| [20_b_ground_goal.jpg](20_b_ground_goal.jpg) | [File:KumagayaRugbyGround-B_01.jpg](https://commons.wikimedia.org/wiki/File:KumagayaRugbyGround-B_01.jpg) | Wakuna99 | CC BY-SA 4.0 |
| [21_c_ground.jpg](21_c_ground.jpg) | [File:Kumagaya_Rugby_Ground_C_-_Aug_8__2026.jpg](https://commons.wikimedia.org/wiki/File:Kumagaya_Rugby_Ground_C_-_Aug_8__2026.jpg) | Nori Norisa | CC BY 4.0 |
