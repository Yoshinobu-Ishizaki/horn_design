# model202701

Last updated: 2026-12-27

愛称は Pine。[model202611](../model202611/README.md)(Dahlia)を元にした、オリジナルの巻の F/B♭ フルダブルホルン。設計中で、今あるのは植込・第 1〜3 の抜差・ベル・1番管・2番管だけ。

## 設計の方針

1. **第 1〜4 植込の並びは Dahlia のまま。**
2. **ベルは bell03。** 回転 15°・傾き 4.5° は Dahlia と同じ。曲げの内側の円の中心は (5, −50, 48) で、Y を Dahlia の −60 から model_k・[model_milano](../model_milano/README.md) と同じ −50 にする。
3. **第 1〜3 の抜差は共通の部品。** 第 3 の頭管と差し込み方は model_milano と同じ新しい形(仮)。
4. **1番管・2番管は Dahlia と同じ型(案)。** ベルの位置に合わせて描き直し、左の C まで曲率を連続にした(`ocp/p_branch1.py`)。

## 表示する

```bash
uv run python cad/model202701/ocp/model202701.py
```
