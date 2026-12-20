# 計算・表示を速くする工夫

形を直して表示し直すたびに、モデル全体を作り直さない。model202611 で作り込んだ工夫(`cad/model202611/worklog.md` の #2・#4、
`cad/valves/worklog.md`)と、model_a103 で分かったつまずき(2026-12-13)をまとめる。新しいモデルを始めるときは、最初からこの形で書く。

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
