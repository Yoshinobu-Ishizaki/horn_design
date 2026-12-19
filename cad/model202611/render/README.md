# model202611 のレンダリング(回転する GIF)

組立全体を Blender(Cycles)で写実的にレンダリングし、モデルの Y 軸まわりに 1 回転させた GIF にする。

![model202611](model202611_turntable.gif)

- 最初のコマは (-x, y) 向きが正面(画面の右が -X、上が +Y。-Z 側から少し上から見る)。そこから Y 軸まわりに 360°、72 コマ(5° おき)、5 fps で 1 回転 14.4 秒(ゆっくり回す)。大きさは 640 px(GIF 6.6 MB。2026-12-12 に完成モデルで描き直し)。
- 形: ビューアに最後に出した組立全体(`output/viewer_registry`)。芯線などの線だけの形は除く。
- 材質: 真鍮(ラッカー仕上げの金色、管と植込管)、洋白(銀色: 外管・桂・マウスピース・ベルスクリュー・レバー部品・バルブキャップ・回転台・ストッパ・支柱・指掛け・引手環・補強板・吹込管の補強管)、ゴム(黒)。分け方は `top_spin_gif.material`。
- 光: Blender 付属のスタジオ用の環境光(`studio.exr`)と、柔らかい主光 1 つ。床は影だけを写す。

## 手順

```
uv run python cad/model202611/render/export_meshes.py      # 部品ごとの STL と parts.json(output/render/model202611、git 管理外)
nice -n 19 blender -b -t 3 -P cad/model202611/render/render_turntable.py -- --frames 72 --size 640 --samples 32   # 連番画像(1 コマ約 2 分半、3 スレッド・優先度を下げて背後で。途中で止めたら --skip 1 で続きから)
uv run python cad/model202611/render/make_gif.py --fps 5 --size 640  # model202611_turntable.webp(animated WebP。同じ 72 コマで GIF 6.6 MB → 約 1.0 MB)
```

- Blender は 5.3(`~/opt/blender-5.3.0-linux-x64/blender`、公式の tarball を展開したもの)。
- 1 コマだけ試すときは `--only 0`。
- 上の画像は 2026-12-12 の GIF のまま。次に描き直したら、WebP に差し替えて GIF を消す(作り直すたびにはコミットしない)。
- 形を変えたら、ビューアに組立全体を出し直してから(viewer_registry が更新される)`export_meshes.py` からやり直す。

## 軽い回転 GIF(Blender なし)

![model202611 top view spin](model202611_top_spin.gif)

```
uv run python cad/model202611/render/top_spin_gif.py --remesh   # model202611_top_spin.gif(60 コマ、400 px、約 1.3 MB)
```

- top view(+X が左・+Y が上、−Z 側から見る)から、Y 軸まわりに 1 回転。面の向きによる陰影だけで、奥から塗る。
- 色は部品名で分ける: 銀色(外管・桂・マウスピース・ベルスクリュー・レバー部品・バルブキャップ・回転台・ストッパ・支柱・指掛け・引手環・補強板・吹込管の補強管)、真鍮色(管と植込管)、黒(ゴム)。
- `--remesh` なしなら、前に分けた三角形(output/render/model202611/top_spin_mesh.npz)を使い、色だけ決め直す。
