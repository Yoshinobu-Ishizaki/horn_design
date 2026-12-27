# model202611 のレンダリング(回転するアニメーション)

組立全体を Blender(Cycles)で写実的にレンダリングし、モデルの Y 軸まわりに 1 回転させた animated WebP にする。

![model202611](model202611_turntable.webp)

- 最初のコマは (-x, y) 向きが正面(画面の右が -X、上が +Y。-Z 側から少し上から見る)。そこから Y 軸まわりに 360°、72 コマ(5° おき)、5 fps で 1 回転 14.4 秒(ゆっくり回す)。大きさは 640 px(2026-12-19 に a103 の部品を差し替えたモデルで描き直し、animated WebP に)。
- 形: ビューアに最後に出した組立全体(`output/viewer_registry`)。芯線などの線だけの形は除く。
- 材質: 真鍮(ラッカー仕上げの金色、管と植込管)、洋白(銀色: 外管・桂・マウスピース・ベルスクリュー・レバー部品・バルブキャップ・回転台・ストッパ・支柱・指掛け・引手環・補強板・吹込管の補強管)、ゴム(黒)。分け方は `top_spin_gif.material`。
- 光: Blender 付属のスタジオ用の環境光(`studio.exr`)と、柔らかい主光 1 つ。床は影だけを写す。

## 手順

```
uv run python cad/model202611/render/export_meshes.py      # 部品ごとの STL と parts.json(output/render/model202611、git 管理外)
nice -n 19 blender -b -t 3 -P cad/model202611/render/render_turntable.py -- --frames 72 --size 640 --samples 32   # 連番画像(1 コマ約 2 分半、3 スレッド・優先度を下げて背後で。途中で止めたら --skip 1 で続きから)
uv run python cad/model202611/render/make_gif.py --fps 5 --size 640 --quality 75  # model202611_turntable.webp(animated WebP。同じ 72 コマで GIF 6.6 MB → 1 MB 未満)
```

- Blender は 5.3(`~/opt/blender-5.3.0-linux-x64/blender`、公式の tarball を展開したもの)。
- 1 コマだけ試すときは `--only 0`。
- 形を変えたら、ビューアに組立全体を出し直してから(viewer_registry が更新される)`export_meshes.py` からやり直す。

## GitHub のランナーで描く

手元の計算機を使わずに、12 台に分けて描ける(`.github/workflows/render-turntable.yml`)。モデルは model202611・model_a103・model_horner・model_milano から選ぶ。

```
gh workflow run render-turntable.yml -f model=model_milano      # main に入った版で動く。別のブランチの形なら --ref <ブランチ>
gh run download <実行の番号> -n turntable-model_milano          # できた animated WebP(14 日で消える)
```

- リポジトリには自動で入れない。見て良ければ、手で置いてコミットする。
- 公開リポジトリの標準のランナーなので無料。大型のランナーは有料なので使わない。

## 軽い回転アニメーション(Blender なし)

![model202611 top view spin](model202611_top_spin.webp)

```
uv run python cad/model202611/render/top_spin_gif.py --remesh   # model202611_top_spin.webp(60 コマ、400 px、約 0.5 MB)
```

- top view(+X が左・+Y が上、−Z 側から見る)から、Y 軸まわりに 1 回転。面の向きによる陰影だけで、奥から塗る。
- 色は部品名で分ける: 銀色(外管・桂・マウスピース・ベルスクリュー・レバー部品・バルブキャップ・回転台・ストッパ・支柱・指掛け・引手環・補強板・吹込管の補強管)、真鍮色(管と植込管)、黒(ゴム)。
- `--remesh` なしなら、前に分けた三角形(output/render/model202611/top_spin_mesh.npz)を使い、色だけ決め直す。
