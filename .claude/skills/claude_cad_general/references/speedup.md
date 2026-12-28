# 計算・表示を速くする工夫

形を直して表示し直すたびに、モデル全体を作り直さない。model202611 で作り込んだ工夫(`cad/model202611/worklog.md` の #2・#4、
`cad/valves/worklog.md`)と、model_a103 で分かったつまずき(2026-12-13)、model_horner で分かったつまずき(2026-12-21)をまとめる。
新しいモデルを始めるときは、最初からこの形で書く(**0 のチェックリスト**)。

## 0. 部品を作るときの書き方(必須。頼まれた部品は最初からこの形で書く)

ユーザーに「速くして」と言われてから直すのではない。部品・支柱・桂・管を足すコードは、**最初から**次の形で書く
(model202611・model_a103・model_horner で、そのたびに言われてから直した。2026-12-21 に一般化)。

### 0.1 ひな形

```python
from shape_cache import memo, part   # cad/valves/ocp/shape_cache.py

@memo("horner_f4_brace_point")       # 位置・向きの探索(芯線の点取り・最適化・brentq)は数値として覚える
def f4_brace_point():
    w = TB.f4_centerline()
    ...                              # 点を何千取っても、2 回目からは 0 秒
    return C, T

@part("horner_f4_bell_brace")        # 部品を返す関数はまるごと包む(引数がキー、形の引数は指紋)
def f4_bell_brace():
    C, T = f4_brace_point()
    with m202611.borrowed():         # 他のモデルの作り方を借りる(6)
        import f_slide_braces as FSB
        out, info = FSB.back_to_back("brace_f4_bell", TB.f4_centerline(), 6.4, bell(), Y)
    return dict(out)
```

- **関数の外(キャッシュの判定の前)に重いことを書かない。** 芯線を作る・点を取る・最適化・大きな形の `fingerprint` は全部 `@part` / `@memo` の関数の中。
  horner では支柱の位置を決める 3 万点の `position_at` を判定の前に書き、表示のたびに 24 秒かかった。
- 依存は自動で記録される(中で動いた cad/・src/ の関数のソース、読んだ定数、データファイル、argv)。キーを手で作らない。
  引数で渡す形は指紋になる。毎回変わる値(時刻・乱数)を引数にしない。浮動小数は丸めてから渡す。
- builder を内側の関数・ラムダにしない(それを含む関数のソースで代表され、1 行直すと全部作り直しになる)。`@part` は関数をそのまま使う。
- 部品の関数を書いたら、**同じプロセスで 2 回呼んで 2 回目が 0 秒台、別のプロセスでも当たる**ことを確かめてから表示する。
- 表示は `claude_cad.viewer.show`。`[show] 開始から N 秒、キャッシュ 当たり a・作った b` を見る。表示のたびに、**作ったのが変えた部品だけ**か、
  変えていない部品が次の表示で作り直されず**数十秒以内**かを見る。確かめるためだけに同じ物をもう 1 度表示しない(2026-12-22 ユーザー指示)。60 秒を超えると Stop hook が止める(7)。

### 0.2 これまでの工夫の一覧(どれも最初から入れる)

| 工夫 | どこで分かったか |
|---|---|
| 部品ごとに shape_cache で覚え、使った関数・値・ファイルで当たり外れを決める | model202611(cad/valves/worklog)・a103 #56(142 → 38 秒) |
| キーの浮動小数・形の指紋を 9 桁に丸める(実行ごとの最後の桁でキーが変わらない) | model202611 #4 (a)(g)(p) |
| 確かめるだけの計算(断面の途切れ・距離・干渉)は `--check` のときだけ | model202611 #4 (d)(j)、CLAUDE.md |
| 弧長で多数の点は `GCPnts_UniformAbscissa` の 1 回の走査(`position_at` を数千回呼ばない) | model202611 #4 (e)(100 → 2 秒) |
| 曲線の全長は辺ごとに 1 度だけ(shape_cache が Edge.param_at を差し替え) | model202611 #4 (h) |
| Bernstein 基底・Bezier の重みは (次数, 点数) ごとに 1 度だけ | model202611 #4 (f)(i) |
| cKDTree の `query` に `distance_upper_bound` | model202611 #4 (i) |
| 最適化の解(Nelder-Mead・differential_evolution・刻みの探索)は `memo_value` / `@memo` | model202611 #4 (c)(m)(o)、horner |
| 組立にすでにある部品は作り直さず渡す(同じ形を 2 度作らない) | model202611 #4 (k) |
| 管の掃引は辺ごと、プロセスの中で同じ U 字は 1 度だけ(`with_solid=False`) | model202611 #4 (l)(n) |
| import・起動は常駐の `warm.py` で省く | cad/valves(2) |
| 点群の平面の法線は `np.linalg.svd(..., full_matrices=False)` | horner(100 秒) |
| 何十回も呼ばれる置き方の行列(`bell_matrix`)・芯線の作図は `@memo` | horner(13 秒) |
| 他のモデルのモジュールは消さず・パスも戻さず借りる、名前を重ねない | horner(6) |

## 1. 形のキャッシュ(shape_cache)

`cad/valves/ocp/shape_cache.py`。部品ごとに `cached(tag, params, __file__, builder)` で包む。作るときに実際に動いた関数のソース・
読んだ定数・データファイル・引数を依存として覚え、それが同じなら作らずに読む。純粋な数値の計算は `memo_value`。

- **builder は部品ごとにモジュールの関数にする**。ラムダや内側の関数は、それを含む関数のソースで代表されるので、
  `build()` の中のラムダにすると `build()` を 1 行直しただけで全部の部品が作り直しになる。引数は `functools.partial` で渡す。
- **スクリプトを直接実行するときは、モジュール名をそろえる**。`python foo.py` だと `foo` は `__main__` になり、
  ほかのモジュールが `import foo` したものと別物になる。依存の記録(`('val', '__main__', 'X')` と `('val', 'foo', 'X')`)が
  実行の仕方で変わって、毎回外れる。`if __name__ == "__main__":` では `import foo; foo.main()` と呼ぶ。
- 外れた理由は `SHAPE_CACHE_LOG=1` で出る(「… は使えない((...) が変わった)」)。遅いと感じたらまずこれを見る。
- 確かめるときは `SHAPE_CACHE_VERIFY=1`、使わないときは `NO_SHAPE_CACHE=1`。
- キーにする浮動小数は丸める(実行ごとの最後の桁の揺れでキーが変わらないように)。

## 2. 常駐プロセス(warm.py)

`cad/valves/ocp/warm.py`。build123d・OCP・scipy・ocp_vscode の import(数秒)を毎回しない。

    OCP_VIEWER_PORT=3939 PYTHONDONTWRITEBYTECODE=1 uv run python cad/valves/ocp/warm.py serve   # 1 回だけ、動かしたまま
    python3 cad/valves/ocp/warm.py run <スクリプト> [引数...]                                       # 0.05 秒で始まる

実行のたびに cad/ の自分たちのモジュールは import し直す。**src/claude_cad/ は読み直さない**ので、そこを直したら `warm.py stop` → `serve` で起動し直す。

## 3. 距離・重なりの計算

- **ユーザーの指示があるときだけ**計算する(表示のたびに走らせない。`--check` のときだけにする。形を足した・動かした後の念のためのチェックもしない)。
  hook `.claude/hooks/gap_check_guard.py`(PreToolUse・Bash)が、距離の計算(distance_to、cKDTree、BRepExtrema、claude_cad.clash、--check)を
  含むコマンドを止める。ユーザーが隙間を測る・隙間を条件に形を探すよう指示したときだけ、コマンドに `# GAP_CHECK_REQUESTED` を書いて通す。
- **組立全体を作ってから測らない**(2026-12-20): 動く物が動く範囲の箱に掛かる部品だけを、保存済みの形(shape_cache・個別の `_cached`)から読む。
  概算は表面の点(tessellate 0.15〜0.2 + cKDTree)で、厚み方向のずれも入れる。正確な `distance_to` は近い 1〜2 組だけ。`timeout` を付け、経過時間つきの途中経過を flush して出す。
  hook は `uv run` のコマンドが実行する `.py` の中身も調べ、全体を作る書き方(`.build()`・`--whole`・`runpy` など)と `timeout` のない実行を止める。
  ユーザーが全体の干渉チェックを指示したときだけ `# WHOLE_MODEL_CHECK_REQUESTED` を付ける。
- 管どうしの距離は、形(ソリッド)ではなく**芯線の点と半径**で測る(芯どうしの距離 − 半径の和)。管はこのカプセルの中に入る。
- 比べる相手の芯線の点は**一度だけ取り出して保存**し(npz)、探索の中では形を作り直さない。
- **近い所だけ**を調べる: cKDTree の `query(..., distance_upper_bound=D)` で、D より遠い点は探さない。外形の範囲(bbox)が
  離れている組は飛ばす。
- 部品の組の干渉をまとめて調べるときは `claude_cad.clash`(bbox → 芯線のカプセル・三角形分割で下限 → 近い組だけ正確に。
  結果は形の SHA-1 で覚える)。
- 2 回目からは `python -m claude_cad.clash_diff <モデル名>`: 前回の形と結果(`output/clash_base/`)と比べ、変わった部品を含む組だけを調べて、基準を置き換える。
- 点群の平面の法線を `np.linalg.svd(P - c)` で取るときは **`full_matrices=False`**(既定の True は N×N の行列まで作る。
  model_horner の吹込管で、点数千の svd が 1 回の表示で計 100 秒かかっていた。2026-12-21)。
- 表示のたびに何十回も呼ばれる置き方の行列など(`bell_matrix`)は `memo_value` で覚える(lru_cache だと依存が外側のキャッシュに伝わらない)。
- 弧長で多数の点を取るときは `position_at` を数千回呼ばない(1 回ごとに全長を積分し直す)。GCPnts_UniformAbscissa で 1 回走査。

## 4. 管の作り方

- 曲がった管は**辺ごとに掃引**する(MakePipeShell、補正フレネ、だめならフレネ)。長い芯線を 1 本の Wire のまま掃引すると
  遅く、形も壊れやすい。円のロフトは継ぎ目がねじれて線がうねって見えるので使わない。
- 多数の点を通すスプライン(数百点)は掃引に失敗しやすい。40 点ほどで引き直すと通ることがある(ずれを測って確かめる)。
- 点を通すスプライン(`Edge.make_spline`)で端の接線を与えるときは `scale=False`(接線を単位のまま)。既定の `scale=True` では長い区間の端に小さなループができ、曲げ半径 0 になったことがある。曲率は position_at の点ではなく `GeomLProp_CLProps` で曲線から直接測る。
- 芯線の端で曲率が 0(直線と G2 でつないだ曲線)だと、補正フレネ(SetMode(False))は端の向きが決まらず掃引が失敗する(テーパの法則の掃引で起きた。0.01 ずらすと通る)。`variable_pipe_law(..., binormal="discrete")`(SetDiscreteMode)を使う。肉厚は外径・内径の詰まった管の差で付ける。
- 点列を細かい許容で B スプラインに当てはめると、数値の誤差まで拾って曲率が波打つ。制御点を少なく決めて最小二乗で当てはめる(u_bow は 10 点、5 次、左右対称)。曲線の高さなどを足すときも、点を通すのでなく、パラメータの式で制御点を求める(2番管: 7 次に上げて節点を足し、z の制御点を最小二乗)。
- 管の和(fuse)は壊れることがあるので、区間を並べた Compound のままでよい(軽い組立のモデル)。

## 5. 探索

- 曲線の形の探索(Bézier の制御点の長さなど)は numpy の点列で行い、形は最後に 1 回だけ作る。
- Bernstein 基底は (次数, 点数) ごとに 1 度だけ作る。

## 6. 他のモデルのモジュールを借りるとき(2026-12-21、model_horner)

model_horner は model202611 の部品の作り方(支柱・座・指掛け・吹込管の掃引など)を借りている。最初は借りる間だけ import のパスを足し、
**出るときに借りたモジュールを `sys.modules` から全部消して**いた(同じ名前の mouthpipe を取り違えないため)。ところが shape_cache は、
キャッシュを使ってよいかを「作るときに読んだ値((val, モジュール名, 名前))を引き直して」決める。消したモジュールはパスも外れていて引けず、
「変わった」扱いになって **表示のたびに全部作り直し**、支柱 1 個を足して表示するのに約 10 分かかった。

- **借りたモジュールは消さない。import のパスも戻さない**(後ろに足したままにする。`cad/model_horner/ocp/m202611.py` の `install()`)。
  キャッシュの判定は、新しいプロセスでは借りる前に走る。そのときパスに無いと引けない。
- shape_cache は、import のパスに無いモジュールでも、`cad/`・`src/` の下に同じ名前の `.py` がただ 1 つなら、そのフォルダをパスの後ろに足して読む
  (ほかのモジュールが読まれたときにだけパスに入る brace_core・finger_hook などのため)。だから**モジュールの名前はリポジトリの中で重ねない**のがよい。
- **名前を重ねない**。依存はモジュール名で覚えるので、借りる側と借りられる側に同じ名前の `.py` があると取り違える
  (horner の `mouthpipe.py` は `horner_mouthpipe.py` に改名)。`borrowed()` は最初に名前の重なりを調べて止める(`check_names`)。
- model_a103 の `valve_layout._model202611_path` は、名前が重なるモジュールだけ消している(同じ問題を起こしうる。触るときは直す)。
- 依存の値が引けないと、shape_cache は SHAPE_CACHE_LOG が無くても `[shape_cache] 警告: 依存の値 … を引けない` を出す。これが出たら必ず直す。

## 7. 漏れを防ぐ仕組み(2026-12-21)

- `claude_cad.viewer.show` が表示のたびに「開始から表示までの秒数・キャッシュの当たり/作った数・作り直した理由・引けない依存」を出し、
  `output/viewer_registry/timing.jsonl` に足す。
- Stop hook `.claude/hooks/slow_show_guard.py`: 前の確認より後の記録に、60 秒(`SLOW_SHOW_S`)を超えた表示か引けない依存があれば、
  1 度だけ終了を止めて原因を調べさせる。変えた部品の作り直しだけで遅かったなら、その旨と秒数をユーザーに書いて終えてよい。
- PostToolUse hook `.claude/hooks/speedup_reminder.py`(Write・Edit): cad/ の下で表示・組立の `.py` が shape_cache を使っていない、
  または `sys.modules` から消す書き方があるときに知らせる。
- shape_cache の `summary()`: このプロセスの当たり外れ。
