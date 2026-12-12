# model202611

Last updated: 2026-12-12

![model202611 top view spin](render/model202611_top_spin.gif)

2026 年 11 月から設計したホルン(F/B♭ フルダブル)の 3D モデル。管・植込・抜差・支柱・レバーまで、すべての部品を Python のコード([build123d](https://github.com/gumyr/build123d))で作り、上流の寸法を変えれば下流の形も作り直される。
2026-12-12 に完成とした(タグ `model202611-completed`)。

上の GIF は top view(+X が左・+Y が上、−Z 側から見る)から始めて、縦軸(Y 軸)まわりに 1 回転させたもの。銀色は外管・桂・支柱・レバー部品など、真鍮色は管と植込管。

設計中に見ている OCP CAD Viewer の画面(部品ごとに色分けしたもの):

![model202611 in OCP CAD Viewer](render/model202611_ocp_viewer.png)

## クイックスタート

[uv](https://docs.astral.sh/uv/) を入れておく。

```bash
git clone https://github.com/Yoshinobu-Ishizaki/horn_design.git
cd horn_design
uv sync
```

### モデルを組み立てて表示する

モデルは OCP CAD Viewer に送って表示する。VS Code の拡張 OCP CAD Viewer を使うか、VS Code なしならブラウザ版を使う。

```bash
# (VS Code を使わないとき)ビューアを起動し、ブラウザで http://127.0.0.1:3939/viewer を開く
uv run python -m ocp_viewer --port 3939 &

# 計測用のバックエンドを起動し、このリポジトリが使うビューアを記録する
uv run python -m ocp_vscode --backend --port 3939 &
uv run python -m bope_claude_cad.viewer bind 3939

# 楽器全体を組み立てて表示する
uv run python cad/basic_parts/ocp/finger_hook_on_assy.py --whole
```

- 途中の形は `output/cache/` に覚えておき、次からはそこから読む。キャッシュが空の最初の組立は約 9 分(2026-12-08 の計測)、2 回目からは表示まで含めて 1 分ほど。
- 表示した部品は `output/viewer_registry/` に記録される(部品ごとの BREP)。ビューアのホバーで出る部品名で、`uv run python -m bope_claude_cad.pick_id --part <部品名> faces <ID>` のように面を引ける。
- 確認用の計算(隙間・断面の途切れなど)は `--check` を付けたときだけ走る。

### 回転する GIF を作る

```bash
uv run python cad/model202611/render/top_spin_gif.py --remesh   # 最後に表示した組立から render/model202611_top_spin.gif
```

写実的なレンダリング(Blender)は [render/README.md](render/README.md)。

## フォルダ

| フォルダ | 中身 |
|---|---|
| `model_paths.py` | スクリプトの import パスとルートを決める |
| `bb_length/` | B♭ 管の芯線長の集計(部品ごと) |
| `valve_assy/` | 植込組立: `bb34/`(B♭ 第 3 → 第 4)、`bb_return/`(B♭ 戻り)、`ferrules/`(桂)、`bb2_slide/`・`f2_slide/`(第 2 抜差の指掛け) |
| `body_assy/` | 管体組立: `branch2/`(1番管・2番管)、`main_aux_tube/`(主管補助管)、`main_slide/`(主管抜差)、`mouthpipe/`(吹込管)、`mouthpiece/`、`f_slide/`(F 管周りと支柱) |
| `bell_assy/` | 朝顔 1番管組立: ベルスクリューの支柱座、ベル胴の補強板、リムのフチ巻き |
| `render/` | 回転する GIF |

共通の部品は `cad/` の直下にある: `bell03`(ベル + 1番管)、`valves`(ロータリーバルブと抜差)、`tubes`(桂など)、`bows`(頭管)、`braces`(支柱)、`bellscrew`、`lever`・`lever_base`・`lever_holder`・`lever_bearing`、`mouthpiece`、`rotor`、`basic_parts`(指掛け)。
作業の記録は各フォルダの `worklog.md`。

## 設計の手順

途中のやり直しは除き、最終的な形に至る手順だけをまとめる。座標は管体組立のワールド(mm)。

### 1. メンズールと音響

- 管の内径の分布(メンズール)は `mensur/`。ベルはべき型、吹込管は log 型(s = 1.75)。
- 入力インピーダンスは `impedance/model202611/` で計算し、B♭・F 管の共鳴の位置(f′)を見ながら、各部の長さを決めた。

### 2. ベル(bell03)

- 芯線と L-D 表(芯線に沿った距離と直径)から可変断面スイープで内面を作り、板厚 0.4 を付ける(`cad/bell03/`)。
- 組立の姿勢: 設計の座標(リム中心が原点、直管部は +Y)を、Z 軸まわりに +15°。そのうえで、曲げの内側の円の中心を (5, −60, 48) に置き、いちばん高い点の接線まわりに 4.5° 傾ける。

### 3. 植込組立(valve_assy)

- ロータリーバルブ 4 つ(第 1〜第 3 は F/B♭ の 2 階建て、第 4 は切り替え)を並べる(`cad/valves/`)。
- ローターの中の流路の長さは、枝管の角から中心へ向かう孔軸と y = ±6.4 の直線の交点を通り、ポート 12.8 で隣の枝管へ抜けるものとして数える。
- B♭ 第 3 → 第 4(`bb34`): ピッチ 46 の U 字管、X 向きの直管、L 字管で第 4 の 2 階へつなぐ。
- B♭ 戻り(`bb_return`): 第 4 の 1 階右下の枝管からピッチ 40 の U 字管、両端の直線と G2 のスプラインで第 1 の 2 階右上へつなぐ。
- 抜差(第 1〜第 3、B♭・F): 中管・外管・頭管・桂。同じ番号の B♭ と F の外管は同じ長さにそろえる(第 1・第 3 は 67、第 2 は 39)。第 2 抜差は、5 mm 抜いたときに B♭ の第 8 倍音が 100 セント下がるように頭管の直線部を決める。
- 植込どうしの継ぎ目に桂、F 管側の桂にレバー支持台。レバー(4 本)・レバーホルダ・軸受。第 2 抜差の頭に指掛け座と引手環。

### 4. 管体組立(body_assy)

- 1番管・2番管(`branch2`): ベルの細い端から 1番管がベルに沿って曲がり、x = 25 の桂で 2番管(L 字)に替わって、第 4 の 2 階右下の枝管に入る。2番管の L は平面に収める。
- 主管補助管(`main_aux_tube`): 第 4 から主管抜差へ。補助管 1・2 に分け、どちらも G2 のスプライン(内角 90°)。
- 主管抜差(`main_slide`): 主管頭平面(z = −0.06624·y + 75.6983)に中管 2 本(39・54)、主管頭(ピッチ 40 の U 字)、外管と桂。
- 吹込管(`mouthpipe`): 入口と太い端は上流(主管抜差の中管 2 の先)から決まる。ベルに沿うガイドの円弧に沿う芯線(芯線長 約 497)。補強管(L 100)、吹込桂、補強板、ベルとの支柱。マウスピースを差す。
- F 管周り(`f_slide`): F 管抜差の中管 2 本を主管頭平面に置き、F 管 1(第 4 → F 管抜差、右側の経路)と F 管 3(F 管抜差 → 第 3、左側の経路)を、ベルの曲げの内側に沿う G2 の曲線でつなぐ。F 管抜差の X 位置で F 迂回路の長さを合わせる(F − B♭ の f′ の差が約 +10 セント)。

### 5. 支柱と座

- 座のブランクは楕円 18 × 6、板厚 0.7。管(円筒)には巻き付け、ベルなどの曲面には `surface_map` で長さを保って貼る(`cad/braces/`)。
- 芯は菱形断面の回転体(両端 ⌀3.5、中央 ⌀5)。離れが小さいところは、座 2 枚を背合わせにする。
- 抜差の外管どうし、桂どうし、頭管の近づくところ、F 管・吹込管・U 字管とベルの間などに立てる。ベルの側では、ベルの法線に芯を出し、管の側の座で芯を斜めに切る所もある。
- ベルスクリューのところに大きい支柱座(楕円 30 × 20)と 1番管への支柱、ベル胴に補強板(`bell_assy`)。

### 6. フチ巻き(bell_assy)

- 断面で作図する: ベルの内面の線を 1.5 ずらした線と x = 150 の交点を中心に R1.5 の円。内面・外面をその接点で切り、板の先がフチ輪(⌀2.2 の線材のトーラス)を 317° 巻く形を Y 軸まわりに回す(`bell_assy/ocp/bell_rim.py`)。

### 7. 指掛け

- 左手の指掛けを付けて、楽器全体が完成する(`cad/basic_parts/ocp/finger_hook_on_assy.py`)。
