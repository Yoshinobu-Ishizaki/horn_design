# model202611 のレンダリング(回転する GIF)

組立全体を Blender(Cycles)で写実的にレンダリングし、モデルの Y 軸まわりに 1 回転させた GIF にする。

![model202611](model202611_turntable.gif)

- 最初のコマは (-x, y) 向きが正面(画面の右が -X、上が +Y。-Z 側から少し上から見る)。そこから Y 軸まわりに 360°、144 コマ(2.5° おき)、15 fps で 1 回転 9.6 秒。大きさは 640 px(GIF 13.1 MB)。
- 形: ビューアに最後に出した組立全体(`output/viewer_registry`)。芯線などの線だけの形は除く(99 部品)。
- 材質: 真鍮(ラッカー仕上げの金色)と、洋白(抜差の外管・中管、継ぎ目の輪、止め、ベルのねじ)。
- 光: Blender 付属のスタジオ用の環境光(`studio.exr`)と、柔らかい主光 1 つ。床は影だけを写す。

## 手順

```
uv run python cad/model202611/render/export_meshes.py      # 部品ごとの STL と parts.json(output/render/model202611、git 管理外)
blender -b -P cad/model202611/render/render_turntable.py -- --frames 144 --size 640 --samples 32   # 連番画像(1 コマ約 55 秒、CPU 4 コア)
uv run python cad/model202611/render/make_gif.py --fps 15  # model202611_turntable.gif
```

- Blender は 5.3(`~/opt/blender-5.3.0-linux-x64/blender`、公式の tarball を展開したもの)。
- 1 コマだけ試すときは `--only 0`。
- 形を変えたら、ビューアに組立全体を出し直してから(viewer_registry が更新される)`export_meshes.py` からやり直す。

## 軽い回転 GIF(Blender なし)

![model202611 top view spin](model202611_top_spin.gif)

```
uv run python cad/model202611/render/top_spin_gif.py --remesh   # model202611_top_spin.gif(60 コマ、400 px、約 1.3 MB)
```

- top view(+X が左・+Y が上、−Z 側から見る)から、Y 軸まわりに 1 回転。面の向きによる陰影だけで、奥から塗る。
- 色は部品名で分ける: 銀色(外管・桂・マウスピース・ベルスクリュー・レバー部品・バルブキャップ・回転台・ストッパ・支柱・指掛け・引手環・補強板・吹込管の補強管)、真鍮色(管と植込管)、黒(ゴム)。
- `--remesh` なしなら、前に分けた三角形(output/render/model202611/top_spin_mesh.npz)を使い、色だけ決め直す。
