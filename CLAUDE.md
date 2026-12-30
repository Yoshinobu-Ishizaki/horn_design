# horn_design

ホルンの設計。3D モデルは build123d で作り、VS Code の OCP CAD Viewer(ocp-vscode)で見ながら進める。
スキルは `.claude/skills/`(`claude_cad_general`・`claude_cad_vss`・`claude_cad_surface_map`。claude_cad から移植。読み替えは `claude_cad_general/SKILL.md` の冒頭)。

## 開発ルール

- パッケージ管理は uv のみ(`uv add` / `uv sync` / `uv run`)。pip は使わない。
- 実行は `uv run python ...`、テストは `uv run pytest`、静的解析は `uv run ruff check`。バイトコードを作らないよう `PYTHONDONTWRITEBYTECODE=1` を付ける。
- 3Dモデルは build123d で作る。寸法はmm単位。
- 隙間・距離・重なりの計算は、ユーザーの指示があるときだけ行う(形を足した・動かした後の念のためのチェックもしない)。hook `.claude/hooks/gap_check_guard.py` が、指示の印 `# GAP_CHECK_REQUESTED` のない距離の計算のコマンドを止める。
  - 指示があって測るときも、組立全体を作らない。相手は動く物の範囲(箱)の近くの部品だけに絞り、保存済みの形(shape_cache・個別の `_cached`)から読む。まず表面の点(tessellate + cKDTree)で概算し、正確な `distance_to` は近い 1〜2 組だけ。ユーザーが「概算でよい」と言ったら概算で止める。
  - 実行は `timeout` を付け、経過時間つきの途中経過を flush して出す。数分を超えそうなら、先に絞り方を見直す。
  - hook は、`uv run` のコマンドが実行する `.py` の中身も調べ、組立全体を作る書き方(`.build()`、`--whole`、`runpy` など)と `timeout` のない実行を止める。ユーザーが全体の干渉チェックを指示したときだけ `# WHOLE_MODEL_CHECK_REQUESTED` を付ける。
  - 干渉チェックを指示されたら、前回から変わった部品だけを調べる(2026-12-29 ユーザー指示): モデルを表示してから `timeout 3000 uv run python -m claude_cad.clash_diff <モデル名>`(例: model202701)。基準(前回の形と結果)は `output/clash_base/`。全部の組をやり直すのは、基準が無いときと、ユーザーが指示したとき(`--full`)だけ。
- 共通の実装は `src/claude_cad/`(`vss`・`surface_map`・`viewer`・`pick_id`・`numbered_view`・`history`・`runner`・`annotation`・`screws`・`clash`・`clash_diff`)。`.claude/skills/claude_cad_general/scripts/` の同名ファイルはその写しなので、直したら両方をそろえる。
- OCP Viewer への表示は、修正のたびに視点を戻さない(`show(..., reset_camera=Camera.KEEP)`)。`Camera.RESET` は使わない。
- `show` は `from claude_cad.viewer import show` を使う(`ocp_vscode.show` と引数は同じ)。表示した形を `output/viewer_registry/` に記録し、ホバーの `[部品名 faces_6]` の部品名と ID だけで `uv run python -m claude_cad.pick_id --part <部品名> faces <ID>` と引ける。部品名は必ず `names=[...]` で付ける。
- OCP Viewer を使い始めるときは、計測用バックエンドも必ず同時に起動する(測るかどうかを問わない。最初の `show` の前に済ませる)。ビューアを開いてもらったら、頼まれなくても手順2を `run_in_background` で実行する。
  1. VS Code で OCP CAD Viewer を開いておく(インタプリタはこのリポジトリの `.venv/bin/python`。既定のポートは 3939。`~/.ocpvscode` で確認できる)。
  2. バックエンドを起動して動かしたままにする(すでに動いていれば再起動しない。`.claude/skills/claude_cad_general/scripts/start_ocp_backend.py` は、動いていれば何もせず、ポートを `~/.ocpvscode` から読む): `PYTHONIOENCODING=utf-8 uv run python -m ocp_vscode --backend --port 3939`(`--port` は必須。「Viewer backend started」と出ればよい)。
     続けて `uv run python -m claude_cad.viewer bind 3939` で、このリポジトリが使うビューアを記録する(開いているビューアが1つだけなら自動で記録される)。
  3. 起動後に `show(..., reset_camera=Camera.KEEP)` でモデルを送る。順番が逆だと計測で `KeyError` を出して止まる。「backend is not connected」と出たら、バックエンドが動いていない。
  4. ビューアの距離ツールで測りたい2か所を選ぶ。結果は3Dビューの線と数値、サイドバーの Distance に出る。
  - ビューアを再起動するとバックエンドも止まるので、手順2からやり直す。
- 計算・表示を速くする工夫(形のキャッシュ・常駐プロセス・距離は芯線の点で近い所だけ)は `.claude/skills/claude_cad_general/references/speedup.md`。新しいモデルは最初からこの形で書く。
  - **部品を頼まれたら、最初から `speedup.md` の 0 のひな形で書く**(部品の関数は `@part`、位置の探索・最適化は `@memo`。点取り・最適化をキャッシュの判定の前に書かない)。確かめるためだけに同じ物をもう 1 度表示しない。表示のたびに `[show] 開始から N 秒、キャッシュ 当たり a・作った b` を見て、作ったのが変えた部品だけか、次に表示したとき(変えていない部品が)作り直されず数十秒以内かを確かめる(2026-12-22 ユーザー指示)。
  - 他のモデルのモジュールを借りるときは、`sys.modules` から消さない・同じ名前のモジュールを作らない(speedup.md の 6)。
  - `show` が表示までの秒数を `output/viewer_registry/timing.jsonl` に残し、Stop hook `.claude/hooks/slow_show_guard.py` が、60 秒を超えた表示・引けないキャッシュの依存があれば終了を止めて原因を調べさせる。
- 寸法・注記を重ねるときは `claude_cad.annotation`(詳細は `.claude/skills/claude_cad_general/references/annotation.md`)。
- 生成物(STEP/STL/DXF)は `output/` に出力する(git管理外)。
- リポジトリを分けずに続けるため、大きいバイナリを履歴に積まない(PDF・画像・動画は1版ごとに丸ごと増える)。
  1. 再生成できる生成物(文書の PDF、レンダリングの GIF・動画・画像)は、作り直すたびにはコミットしない。git に入れるのは元(`.typ`・`.md`・スクリプト)。完成版は GitHub の Releases に添付するか、ユーザーが言った節目のときだけコミットする。生成物をステージしそうになったら、コミットの前にユーザーに確かめる。
  2. 入れる画像・動画は小さくする。アニメーションは GIF でなく animated WebP(README に `![](...)` で埋め込める。mp4 は相対パスでは埋め込めない)。静止画は必要な解像度まで落とす。
  3. それでも大きいバイナリ(目安 1 MB 超)を履歴に入れる必要があるときは、Git LFS(`git lfs track`、`.gitattributes` に記録)を使う。無料枠は容量 1 GB・転送 1 GB/月。
  - Claude の hook `.claude/hooks/generated_commit_guard.py` が、Claude の `git commit` で PDF・GIF・WebP・動画と 1 MB を超えるファイルが入るときに止める(ユーザーが手でするコミットは止めない)。ユーザーがそのファイルのコミットを指示したときだけ、コマンドに `# GENERATED_COMMIT_REQUESTED` を付けて通す。勝手に付けない。

## ビューアの無い所(クラウドのセッション)で進めるとき

ユーザーはスマホから画像で確認する(2026-12-26)。VS Code・OCP Viewer・計測用バックエンドは起動しない。

- 初めに `uv sync`。修正したら、表示の代わりに画像を作り、ユーザーに送る(`output/snapshots/`、コミットしない):
  `uv run python cad/model202611/render/snapshot.py --run cad/model_horner/ocp/model_horner.py`(model202611 は `--run cad/basic_parts/ocp/finger_hook_on_assy.py --whole`)。
- 変えた所が見えるように、`--only <部品名の正規表現>` や `--box=x0,y0,z0,x1,y1,z1` で拡大した画像も付ける。向き・使い方は `snapshot.py` の冒頭。
- スクリプトを直接動かすときは `OCP_HEADLESS=1` を付ける(`show` は形の記録だけをし、ビューアには送らない)。
- `output/` は空で始まる。最初の組立は 6〜10 分ほどかかるので、バックグラウンドで動かす。吹込管の芯線(`output/model_a103/`)は無ければ自動で作る(`cad/model_a103/tools/make_mouthpipe.py`)。

## 作業の置き場所

- 設計の作業は `cad/<名前>/` で行う(名前は最初にユーザーに確認する。`cad/` には FreeCAD のファイルもある)。ビューアに出すモデルのコードは `cad/<名前>/ocp/`。`.py` が増えたら `lib/`・`parts/`・`tools/` に分ける。
- 設計中のモデルは model202611(2026-11-25 整理。愛称は Dahlia)。モデル固有の部品は `cad/model202611/` の下に、組立のレベルごとに置く: `bb_length/`(全長の集計)、`valve_assy/`(植込組立: `bb34/`・`bb_return/`)、`body_assy/`(管体組立: `branch2/`・`main_aux_tube/`・`main_slide/`・`mouthpipe/`)。共通の部品(`cad/valves`・`cad/bell03`・`cad/bellscrew`・`cad/bows`・`cad/tubes`)は `cad/` の直下。モデルのスクリプトの import パスとルートは `cad/model202611/model_paths.py` で決める(深さを `parents[n]` で書かない)。部品を足したら `PARTS` に足す。
- ベル(ベル + 1番管)は bell03 を使う(2026-11-23 採用。`cad/bell03/`、音程の検討は `impedance/bell03/`)。bell01・bell02 は比較用。
- 第 1〜3 抜差(F・B♭)は、特殊な例を除いて全モデルで共通の物を使う(2026-12-27 ユーザー指示)。頭管は `cad/bows`(第 3 は `f3bow_slide.py`・`b3bow_slide.py`)、組み立ては `cad/valves`。モデルごとに写しを作らず、変えるときは共通の部品を変えて全モデルを確かめる。
- 吹込管は `cad/model202611/body_assy/mouthpipe/ocp/mouthpipe_try.py` の作図を使う(2026-11-24 採用。芯線 496.927。作業記録は `cad/model202611/body_assy/mouthpipe/worklog.md` の #15)。太い端は主管抜差の中管 2 の先、入口 M と吹込管平面は `mouthpipe.py` の解から取るので、上流が動けば形も追従する。`mouthpipe.py` の芯線(旧設計)は使わない。
- 管体組立の基本姿勢: ベル(ベル + 1番管)は、設計の座標(リム中心 (0,0)、直管部は +Y)をリム中心まわりに Z 軸で +15°(反時計回り)回した姿勢(`cad/bell03/tools/make_centerline.py` の `ASSEMBLY_ROT_Z`)。STEP と表示はこの姿勢で出す。
- 作業フォルダに `worklog.md` を置き、作業履歴を時刻と一緒に記録する(書式は `.claude/skills/claude_cad_general/references/worklog_template.md`)。時刻は追記時に `date +%s` で取り、JST(`TZ=JST-9 date`)も併記する。推測で書かない。

## 社内図面の扱い

- `jigs/*_seat/input/` と `.claude/skills/claude_cad_vss/sample/` は 社内図面(サンプル)。remote が GitHub なので、`.gitignore` で除外してある。commit・push しない。
- RefBell(参照ベル)は `from claude_cad.refs import refbell` で読む(`cl, L, D = refbell()`)。DXF は環境変数 `HORN_REFBELL_DXF`、なければ `jigs/*_seat/input/*_bell_assy.dxf` を実行時に探す。コードにファイル名・機種名を書かない。
