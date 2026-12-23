# 計画

進め方はスキル `blender-real-building`(段階 0〜9)。ひな形は秩父宮(`~/Claude Code/chichibunomiya-rugby`)の一式で、フォルダ名は `kg`。

## ファイル

| ファイル | 中身 |
|---|---|
| `config/dimensions.json` | 寸法のすべて。出どころは docs/reference.md |
| `scripts/kg/pitch.py` | 芝、ライン、ポスト(秩父宮のまま) |
| `scripts/kg/layout.py` | 段の断面を踏み面の一覧に直す(秩父宮のまま) |
| `scripts/kg/stands.py` | 四方の段の躯体と側壁、メインの上(貴賓室・上段・ラウンジ・裏の建物)、記者席の箱 |
| `scripts/kg/roof.py` | メインの片持ちの大屋根・梁・キャットウォーク・青いガラスの妻壁、記者席の屋根 |
| `scripts/kg/seats.py` | 4 色のまだら(上ほど白)、バックスタンドの SAITAMA / KUMAGAYA の文字、メイン上段の白い席 |
| `scripts/kg/details.py` | 縦通路、出入口(西は灰色の箱と W1〜W10 の札)、手すり |
| `scripts/kg/screen.py` | 北西の大型映像装置 |
| `scripts/kg/lights.py` | 照明塔 2 基、キャットウォークの投光器、夜の面の光 |
| `scripts/kg/exterior.py` | 広場、メインの裏の外観と看板、バックスタンドの裏の梁、旗竿。周りは `surround.py`(秩父宮の汎用の部品) |
| `scripts/kg/bground.py` | 東の B グラウンド |
| `scripts/kg/grounds.py` | D・C グラウンド、ソフトボール場、西グラウンド |
| `scripts/kg/ovalfort.py` | D グラウンドの宿泊棟とクラブハウス |
| `scripts/kg/park.py`、`park_ground.py` | 熊谷ドームと陸上競技場、公園の南東の駐車場・広場・並木 |
| `scripts/compare.py` | 参考写真 21 枚と同じカメラで描いて並べる |
| `tools/fitcam.py` | 写真のカメラを点と線から解く。`plane`・`height`・`ground`・`tri` で写真の画素を 3D に戻す |
| `tools/overlay.py` | 解いたカメラでラインを写真に描いて確かめる |
| `tools/osm_kg.py`、`tools/aerial_trees.py`、`tools/plateau/` | 周りのデータを作る |

## 自分で決めたこと

- 季節と時刻: 2019 年ワールドカップの季節(10 月上旬)の 14 時。芝は緑(写真の多くは冬の茶色い芝だが、試合の季節に合わせた)。
- 広告の看板は作らない(写真の看板は実在の企業のもの)。映像装置の中身は施設名の文字だけ。
- 南のサブの映像装置は、裏が写る 2026 年の写真で位置がわかったので作った(2026-12-24)。表の中身は架空。
