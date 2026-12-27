# model_a103

Last updated: 2026-12-27

日本語 | [English](README_en.md)

![model_a103 front view](model_a103_view.webp)

ゲブリューダー・アレキサンダー(Gebr. Alexander)社のホルン 103 型の管の取り回し(レイアウトの型)を学ぶために作った、F/B♭ フルダブルホルンの 3D モデル。管・植込・抜差・支柱・レバー・マウスピースまで、すべての部品を Python のコード([build123d](https://github.com/gumyr/build123d))で作った。
2026-12-19 に完成とした(タグ `model_a103-completed`)。

上の画像は −Z 側から見た姿(`cad/model202611/render/snapshot.py` で描いたもの)で、マウスピースを差し、抜差はすべて差し込んだ姿。

Y 軸まわりに 1 回転させたもの([Blender で描画](../model202611/render/README.md)):

![model_a103 turntable](model_a103_turntable.webp)

## このモデルについて

- **学習のためのもので、コピーではない。**
  - 103 型から学んだのは、植込 4 つの並べ方、第 4 ロータリーの置き方、管の回し方という配置の型だけ。参考にしたのは公開された写真で、寸法は写真から読んだ程度の大まかなもの。
  - 管の内径の分布(メンズール)・ベル・吹込管・ローター・抜差・支柱・レバーなどの部品は、このリポジトリの自前の設計(`cad/` の共通部品と model202611)で作った。
  - 103 型の図面や実測値は使っていない。103 型の音響や寸法を再現したものでもない。
- Gebr. Alexander 社と、103 型を形にしてきた職人の方々に敬意を表する。長く多くの奏者に使われてきた 103 型のレイアウトは、管を限られた空間に収める工夫に満ちていて、それを自分で描き起こしてみることが何よりの勉強になった。
- 社名・型番は、学んだ元を示すためにだけ書いた。このモデルは同社とは関係がなく、同社が認めたり支援したりしたものでもない。

## 全長

芯線の長さの部品ごとの集計は [bb_lengths.csv](bb_lengths.csv)(B♭ 管)と [f_lengths.csv](f_lengths.csv)(F 管)にある。測り方は、マウスピースのリムからベルのリムまで、抜差を差し込んだ姿(抜き量 0)。
2026-12-27 に今の形で集計し直した: B♭ 管 **2755.616 mm**、F 管 **3701.152 mm**。全長の調整はまだ残っている([TODO.md](TODO.md))。

## 表示する

[uv](https://docs.astral.sh/uv/) を入れ、リポジトリの直下で `uv sync` しておく。ビューアとバックエンドの起こし方は [model202611 の README](../model202611/README.md#モデルを組み立てて表示する) と同じ。

```bash
uv run python cad/model_a103/ocp/model_a103.py            # 全体を OCP CAD Viewer に出す
uv run python cad/model_a103/ocp/model_a103.py --press    # 第 4 レバーを押した姿
```

- 吹込管の芯線(`output/model_a103/`、git 管理外)は、無ければ最初に自動で作る。作り直すときは `uv run python cad/model_a103/tools/make_mouthpipe.py --force`。
- 途中の形は `output/cache/` に覚えておき、次からはそこから読む。キャッシュが空のときの最初の組立は時間がかかる。
- 組立の中身は `ocp/valve_layout.py`。ほかのスクリプトが import しているので、名前はそのままにしてある。

## フォルダ

| パス | 中身 |
|---|---|
| `ocp/model_a103.py` | 全体を出す入口 |
| `ocp/valve_layout.py` | 組立: 植込 4 つ、管体、ベル、吹込管、抜差、支柱、レバー、マウスピース |
| `ocp/valve4.py` | 第 4 ロータリー(1 階層・6 つの口) |
| `ocp/tubes.py`・`ocp/slides.py`・`ocp/mouthpipe.py`・`ocp/bow_plane.py` | 管(B♭ 管・F 管・2番管)、F・主管抜差、吹込管の芯線、頭管の平面 |
| `mouthpipe_assy/` | 吹込管の水抜き |
| `tools/` | 全長の集計(`bb_length.py`)、吹込管の芯線の作図 |
| `worklog.md` | 作業の記録 |

共通の部品(`cad/bell03`・`cad/valves`・`cad/bows`・`cad/rotor`・`cad/mouthpiece` など)は `cad/` の直下にあり、[model202611](../model202611/README.md) と共有している。
