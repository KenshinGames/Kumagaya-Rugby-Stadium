# 参考写真との比較

左が参考写真、右がこのモデルを同じ角度から描いたもの。`./run.sh compare` で作り直せる(`--blend` で写真と半透明に重ねた絵も out/compare/ に出る)。
カメラの位置・向き・焦点距離は、写っている芝のライン、ゴールポスト(高さ 13.6 m)、コーナーの点から最小二乗で解いた(tools/fitcam.py、平均 1〜4 画素)。見つかった違いは [../remaining.md](../remaining.md)。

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
