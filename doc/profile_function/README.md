# doc/profile_function

`profile_function.typ`(日本語)と `profile_function_en.typ`(英語版、図は `fig_en/`): メンズールの関数族と傾き減衰量 Λ(逆べき型・log 型・指数型の φ_p 族、双対、小さな Λ の展開、仮想ホルンの入力インピーダンス、Webster 方程式との関係)。

## 作り直し方(リポジトリのルートで)

```
uv run python impedance/profile_function/families.py   # 式の数値での確認(差の最大を表示)
uv run python impedance/profile_function/sweep.py      # 入力インピーダンス(Bb 管、約 30 秒)→ result_sweep.json
uv run python impedance/profile_function/perturb.py    # 断面積の摂動による音程の予測 → result_perturb.json
uv run python impedance/profile_function/analysis.py   # 表(tables.json)と図(fig/*.png)
typst compile --root . doc/profile_function/profile_function.typ
typst compile --root . doc/profile_function/profile_function_en.typ
```

`--root .` は、文書が `impedance/profile_function/tables.json` を読むために要る。
計算の構成は model202611 の Bb 管(`impedance/model202611/model_imp.py` の組み方)で、文書では「仮想のホルン」と呼んでいる。

英語版の図は analysis.py が日本語の図の文字を置き換えて `fig_en/` に書く(置き換え表は analysis.py の `EN`)。本文を直したら、もう一方の言語の文書も合わせて直す。
