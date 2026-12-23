"""作った形・計算の結果をディスク(output/cache/v2/)に覚えて、形を実際に決めたものが同じなら、計算せずに読み込む。

キャッシュの当たり外れ(2026-12-06 から): 「どのファイルを import しているか」ではなく、「作るときに実際に使ったもの」で決める。
  1. 呼び出し側が渡す条件 params と、builder(ラムダ・内側の関数)が閉じ込めている値(形は指紋、配列・数値は中身)
     → 1 段目のキー。
  2. builder を動かしている間に、実際に動いた関数(cad/・src/ の中のもの)を sys.monitoring で記録し、次を「依存」として保存する:
     - fn:   動いた関数のソース(構文木。コメント・空白の違いは無視)。ラムダ・内包表記は、それを含む関数で代表する。
     - val:  その関数が名前で読んだモジュールの値(定数、ほかのモジュールの定数 A2.MB_B も)と、関数の引数の既定値。
     - file: 読んだデータファイル(L-D 表の CSV、DXF など)の中身の SHA-1。
     - argv: 読んだコマンドラインの引数(`--tilt` など)とその値。
     次に呼ばれたとき、保存した依存が今もすべて同じなら当たり(1 つでも違えば作り直す)。中の cached が当たったときは、
     その依存を外側の記録にも足す。
  3. frame(4×4 の変換)を渡すと、形は frame の座標系で覚え、指紋も frame から見た位置で取る。親(たとえばベル)と一緒に
     平行移動・回転しただけなら当たる(結果は frame で置き直す)。frame で使うときは、params も frame の座標で渡すこと。

  cached(tag, params, root_file, builder, frame=None)   builder() は Shape か、Shape・数値の dict・list・tuple を返す。
  memo_value(tag, params, root_file, fn)                純粋な計算(数値・配列)の結果。
  @part(tag) / @memo(tag)                              部品を返す関数・数値を返す関数をまるごと cached / memo_value で包むデコレータ
                                                       (2026-12-21。新しい部品は必ずこれで書く。引数がキーになり、点取り・最適化も中に入る)。
  root_file は互換のために残してある(使わない)。

確かめるとき: SHAPE_CACHE_VERIFY=1 で、当たっても作り直して外形の範囲と体積を比べ、違えば警告する。
キャッシュを使わないとき: NO_SHAPE_CACHE=1。
依存の一覧: `uv run python cad/valves/ocp/shape_cache.py deps <tag>`、無効になったエントリ: `... stale`。

いつも出す警告と記録(2026-12-21 追加。model_horner で、借りたモジュールを捨てていたため依存の値が引けず、表示のたびに全部作り直して約 10 分かかった):
  - 依存の値(val)のモジュールが import できない・名前が無いとき(「変わった」とは別)は、SHAPE_CACHE_LOG が無くても 1 度だけ stderr に出す。
    原因はたいてい、借りたモジュールを sys.modules から消している・import のパスを外している・別のモデルと同じ名前のモジュールがある。
  - 当たり・作った数と、作り直した理由を summary() で返す(claude_cad.viewer.show が表示の時間と一緒に出し、output/viewer_registry/timing.jsonl に残す)。
"""

import ast
import hashlib
import importlib
import json
import os
import pickle
import re
import sys
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
CACHE = ROOT / "output" / "cache"
CACHE2 = CACHE / "v2"
KEEP = 4  # 1 段目のキーごとに残すエントリの数
KEY_DIGITS = 9  # キーにする浮動小数の桁(小数点以下)
_TRACE_PREFIXES = (str(ROOT / "cad") + os.sep, str(ROOT / "src") + os.sep)
_SELF = str(Path(__file__).resolve())
_DATA_SUFFIX = {".csv", ".dxf", ".json", ".txt", ".step", ".stp", ".brep", ".npz", ".npy", ".cad"}


# ---------------------------------------------------------------- 値の指紋

def _round_mat(m, nd=9):
    import numpy as np

    return np.round(np.asarray(m, float), nd) + 0.0  # -0.0 を 0.0 に


def _loc_matrix(shape):
    import numpy as np

    t = shape.wrapped.Location().Transformation()
    return np.array([[t.Value(i, j) for j in range(1, 5)] for i in range(1, 4)] + [[0.0, 0.0, 0.0, 1.0]])


_GFP = {}
_NUM = re.compile(rb"-?\d+(?:\.\d*)?(?:[eE][-+]?\d+)?")  # テキストの BRep の中の数


def geom_fingerprint(shape) -> str:
    """位置(いちばん外の Location)を除いた形の指紋。同じオブジェクトは 1 度だけ計算する。"""
    k = id(shape)
    hit = _GFP.get(k)
    if hit is not None and hit[0] is shape:
        return hit[1]
    import io

    from OCP.BRepTools import BRepTools
    from OCP.TopLoc import TopLoc_Location

    BRepTools.Clean_s(shape.wrapped)  # 三角形分割の有無で指紋が変わらないように
    # テキストの BRep の数をすべて小数 9 桁に丸めて指紋にする(2026-12-08)。同じ作り方の形でも、上流を作り直した実行と
    # キャッシュから読んだ実行とで座標の最後の桁(1e-16)が違うことがあり(吹込管の壁)、バイト列のままの指紋ではキーが変わって
    # 下流(吹込管の支柱など)を毎回作り直していた。書き出しは 0 を整数の「0」、ごく小さい値を小数で書くので、整数も丸めて同じ形にする。
    buf = io.BytesIO()
    BRepTools.Write_s(shape.wrapped.Located(TopLoc_Location()), buf)
    import numpy as np

    raw = buf.getvalue()
    vals = np.round(np.array(_NUM.findall(raw)).astype(np.float64), KEY_DIGITS) + 0.0  # 数だけまとめて丸める(1 つずつより速い)
    h = hashlib.sha1(_NUM.sub(b"#", raw) + vals.tobytes()).hexdigest()
    _GFP[k] = (shape, h)
    return h


def fingerprint(shape, frame=None) -> str:
    """形の指紋(位置を含む)。frame(4×4)を渡すと、frame から見た位置で取る(一緒に動いた形は同じ指紋)。"""
    import numpy as np

    m = _loc_matrix(shape)
    if frame is not None:
        m = np.linalg.inv(np.asarray(frame, float)) @ m
    return hashlib.sha1(f"{geom_fingerprint(shape)}|{_round_mat(m).tobytes().hex()}".encode()).hexdigest()


def _is_shape(v):
    if isinstance(v, type) or not v.__class__.__module__.startswith("build123d"):
        return False
    from build123d import Shape

    return isinstance(v, Shape) and getattr(v, "_wrapped", None) is not None


def _vhash(v, frame=None, depth=0, seen=None):
    """値の指紋(キー用)。形・配列・数値・文字列・入れ子。分からないものは pickle、それもだめなら型の名前。"""
    import numpy as np

    if seen is None:
        seen = set()
    if depth > 6:
        return "deep"
    # 浮動小数は小数 9 桁に丸めて指紋にする(2026-12-08): 上流を作り直した実行と、キャッシュから読んだ実行とで、同じ値の
    # 最後の桁(1e-14 mm 程度)が違うことがあり(f_route_r_joinA の E1)、丸めないとキーが変わって下流まで毎回作り直していた。
    if isinstance(v, float):
        return repr(round(v, KEY_DIGITS) + 0.0)
    if v is None or isinstance(v, (bool, int, str, bytes)):
        return repr(v)
    if isinstance(v, Path):
        return f"path:{v}"
    if isinstance(v, np.ndarray):
        if frame is not None and v.shape == (4, 4) and np.allclose(v, frame, atol=1e-12):
            return "FRAME"  # frame そのもの(builder が M を閉じ込めていても、frame で使うときはキーを変えない)
        if v.dtype.kind in "fc":
            v = np.round(v, KEY_DIGITS) + 0.0  # + 0.0 で -0.0 を 0.0 に
        return "nd:" + hashlib.sha1(np.ascontiguousarray(v).tobytes() + str(v.shape).encode() + str(v.dtype).encode()).hexdigest()
    if isinstance(v, np.generic):
        return _vhash(v.item())
    if _is_shape(v):
        return "shape:" + fingerprint(v, frame)
    if isinstance(v, type):
        return f"cls:{v.__module__}.{v.__qualname__}"
    import enum

    if isinstance(v, enum.Enum):
        return f"enum:{type(v).__module__}.{type(v).__qualname__}.{v.name}"
    if v.__class__.__module__.startswith("build123d"):  # 形以外の build123d の値(空の形、Location、Plane など)
        from build123d import Shape

        if isinstance(v, Shape):
            return "empty-shape"
        w = getattr(v, "wrapped", None)
        if hasattr(w, "Transformation"):  # Location: 行列をそのまま(repr は丸める)
            t = w.Transformation()
            return "loc:" + _vhash([t.Value(i, j) for i in range(1, 4) for j in range(1, 5)])
        if hasattr(v, "origin") and hasattr(v, "z_dir"):  # Plane
            return "plane:" + _vhash([list(v.origin), list(v.x_dir), list(v.z_dir)])
        if hasattr(v, "X") and hasattr(v, "Z") and not hasattr(v, "direction"):  # Vector
            return "vec:" + _vhash([v.X, v.Y, v.Z])
        if hasattr(v, "position") and hasattr(v, "direction"):  # Axis
            return "axis:" + _vhash([list(v.position), list(v.direction)])
        return f"unknown:{type(v).__name__}:{os.urandom(8).hex()}"  # 中身が分からない値: 当てない(安全側)
    if id(v) in seen:
        return "cycle"
    seen.add(id(v))
    if isinstance(v, (list, tuple)):
        return "[" + ",".join(_vhash(x, frame, depth + 1, seen) for x in v) + "]"
    if isinstance(v, dict):
        return "{" + ",".join(f"{_vhash(k, None, depth + 1, seen)}:{_vhash(x, frame, depth + 1, seen)}" for k, x in v.items()) + "}"
    if callable(v) and hasattr(v, "__code__"):
        if not v.__code__.co_filename.startswith(_TRACE_PREFIXES):  # ライブラリの関数: 名前だけ(中身は環境で決まる)
            return f"libfn:{getattr(v, '__module__', '')}.{v.__code__.co_qualname}"
        return f"fn:{v.__code__.co_qualname}:" + _closure_hash(v, frame, depth + 1, seen)
    if hasattr(v, "__dict__") and type(v).__module__ == "types":  # SimpleNamespace など
        return _vhash(vars(v), frame, depth + 1, seen)
    if type(v).__name__ == "module":
        return f"mod:{v.__name__}"
    try:
        return "pk:" + hashlib.sha1(pickle.dumps(v)).hexdigest()
    except Exception:  # noqa: BLE001
        _log(f"キーにできない値 {type(v).__name__}: このエントリは当たらない")
        return f"unknown:{type(v).__name__}:{os.urandom(8).hex()}"  # 中身が分からない値: 当てない(安全側)


def _closure_hash(fn, frame=None, depth=0, seen=None):
    """関数が閉じ込めている値(自由変数)と、引数の既定値の指紋。"""
    vals = []
    for name, cell in zip(fn.__code__.co_freevars, fn.__closure__ or ()):
        try:
            vals.append(f"{name}={_vhash(cell.cell_contents, frame, depth, seen)}")
        except ValueError:  # まだ値の入っていないセル
            vals.append(f"{name}=<empty>")
    if fn.__defaults__:
        vals.append("defaults=" + _vhash(list(fn.__defaults__), frame, depth, seen))
    return hashlib.sha1("|".join(vals).encode()).hexdigest()


# ---------------------------------------------------------------- 依存の記録

_ACTIVE = []  # 作っている途中の builder ごとの依存の集合(外側から)
_PENDING_FILES = []  # 作っている途中に開いたデータファイルのパス(builder ごと)
_SEEN = set()  # この記録の区切りで、もう記録したコード
_TOOL = None
_GUARD = [False]


def _simple(v, depth=0):
    import numpy as np

    if v is None or isinstance(v, (bool, int, float, str, bytes, Path, np.generic)):
        return True
    if isinstance(v, np.ndarray):
        return v.size <= 200000 and v.dtype != object
    if depth < 4 and isinstance(v, (list, tuple)):
        return len(v) <= 2000 and all(_simple(x, depth + 1) for x in v)
    if depth < 4 and isinstance(v, dict):
        return len(v) <= 2000 and all(isinstance(k, (str, int, float)) and _simple(x, depth + 1) for k, x in v.items())
    return False


def _sh(v) -> str:
    return hashlib.sha1(_vhash(v).encode()).hexdigest()[:20]


def _repo_module(m):
    f = getattr(m, "__file__", None)
    return bool(f) and str(Path(f).resolve()).startswith(_TRACE_PREFIXES) and str(Path(f).resolve()) != _SELF


_AST = {}


def _fn_hash(path: str, qualname: str) -> str:
    """ファイル path の中の関数 qualname の構文木の指紋。ラムダ・内包表記はそれを含む関数。見つからなければファイル全体。"""
    try:
        st = os.stat(path)
    except OSError:
        return "missing"
    k = (path, st.st_mtime_ns, st.st_size)
    tree = _AST.get(k)
    if tree is None:
        src = Path(path).read_text(encoding="utf-8")
        tree = (ast.parse(src), hashlib.sha1(src.encode()).hexdigest())
        _AST[k] = tree
    names = [n for n in qualname.split(".") if n != "<locals>"]
    while names and names[-1].startswith("<"):
        names.pop()
    if not names:
        return "module"  # モジュールの直下のラムダ: 中で読む名前(val)で追う
    node = tree[0]
    for n in names:
        found = None
        for sub in ast.walk(node):
            if sub is not node and isinstance(sub, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)) and sub.name == n:
                found = sub
                break
        if found is None:
            return "file:" + tree[1]
        node = found
    return hashlib.sha1(ast.dump(node, annotate_fields=False, include_attributes=False).encode()).hexdigest()[:20]


def _rel(p: str) -> str:
    try:
        return str(Path(p).resolve().relative_to(ROOT))
    except ValueError:
        return str(p)


def _code_deps(code, frame):
    out = set()
    path = code.co_filename
    out.add(("fn", _rel(path), code.co_qualname, _fn_hash(path, code.co_qualname)))
    g = frame.f_globals
    mods = []
    for n in code.co_names:
        v = g.get(n)
        if v is not None:
            if type(v).__name__ == "module":
                if _repo_module(v):
                    mods.append(v)
            elif _simple(v):
                out.add(("val", g.get("__name__", "?"), n, _sh(v)))
        m = sys.modules.get(n)
        if m is not None and _repo_module(m):
            mods.append(m)
    for m in mods:
        for n in code.co_names:
            if n in vars(m):
                v = vars(m)[n]
                if _simple(v):
                    out.add(("val", m.__name__, n, _sh(v)))
    # 引数の既定値(モジュールの直下の関数)
    f = g.get(code.co_name)
    if getattr(f, "__code__", None) is code and f.__defaults__ and _simple(list(f.__defaults__)):
        out.add(("val", g.get("__name__", "?"), f"{code.co_name}.__defaults__", _sh(list(f.__defaults__))))
    return out


def _on_start(code, offset):
    M = sys.monitoring
    fn = code.co_filename
    if not fn.startswith(_TRACE_PREFIXES) or fn == _SELF or code.co_name == "<module>" or "/.history/" in fn:
        return M.DISABLE
    if not _ACTIVE or code in _SEEN:
        return M.DISABLE
    _SEEN.add(code)
    try:
        deps = _code_deps(code, sys._getframe(1))
    except Exception as e:  # noqa: BLE001
        deps = {("fn", _rel(fn), code.co_qualname, f"error:{type(e).__name__}")}
    for s in _ACTIVE:
        s.update(deps)
    return M.DISABLE


def _audit(event, args):
    if event != "open" or not _PENDING_FILES or _GUARD[0]:
        return
    p, mode = args[0], args[1] if len(args) > 1 else None
    if isinstance(p, int) or p is None:
        return
    if isinstance(mode, str) and any(c in mode for c in "wax+"):
        return
    try:
        p = os.fsdecode(p)
    except TypeError:
        return
    p = os.path.abspath(p)
    if Path(p).suffix.lower() in _DATA_SUFFIX and p.startswith(str(ROOT)) and not p.startswith(str(CACHE)) and "viewer_registry" not in p:
        for s in _PENDING_FILES:
            s.add(p)


_AUDIT_ON = [False]


def _ensure_tool():
    global _TOOL
    if _TOOL is not None:
        return _TOOL
    M = sys.monitoring
    # warm.py が作り直したこのモジュールの前の版が取った id("shape_cache")は使い回す(2026-12-06。取りっぱなしで
    # 5 回作り直すと空きがなくなり、_TOOL が None のまま set_events で止まった)
    for t in (4, 3, 5, 1, 2):
        if M.get_tool(t) in (None, "shape_cache"):
            if M.get_tool(t) is None:
                M.use_tool_id(t, "shape_cache")
            M.set_events(t, 0)
            M.register_callback(t, M.events.PY_START, _on_start)
            _TOOL = t
            break
    if _TOOL is None:
        raise RuntimeError("no free sys.monitoring tool id for shape_cache")
    if not _AUDIT_ON[0]:
        sys.addaudithook(_audit)
        _AUDIT_ON[0] = True
    return _TOOL


class _ArgvRec(list):
    """sys.argv の代わり。builder が調べた引数を記録する(`"--x" in sys.argv`、`sys.argv.index("--x")`)。"""

    def _rec(self, k):
        if isinstance(k, str) and k.startswith("-"):
            v = list.__getitem__(self, list.index(self, k) + 1) if list.__contains__(self, k) and list.index(self, k) + 1 < len(self) else None
            for s in _ACTIVE:
                s.add(("argv", k, list.__contains__(self, k), v))

    def __contains__(self, k):
        self._rec(k)
        return list.__contains__(self, k)

    def index(self, k, *a):
        self._rec(k)
        return list.index(self, k, *a)


def _file_sha(p):
    st = os.stat(p)
    k = ("filesha", p, st.st_mtime_ns, st.st_size)
    v = _VALID.get(k)
    if v is None:
        _GUARD[0] = True
        try:
            v = hashlib.sha1(Path(p).read_bytes()).hexdigest()
        finally:
            _GUARD[0] = False
        _VALID[k] = v
    return v


def _traced(fn):
    """fn() を動かし、(依存の集合, 結果) を返す。"""
    M = sys.monitoring
    tool = _ensure_tool()
    deps, files = set(), set()
    outer = not _ACTIVE
    _ACTIVE.append(deps)
    _PENDING_FILES.append(files)
    _SEEN.clear()
    M.restart_events()
    argv0 = sys.argv
    if outer:
        sys.argv = _ArgvRec(sys.argv)
        M.set_events(tool, M.events.PY_START)
    try:
        out = fn()
    finally:
        _ACTIVE.pop()
        _PENDING_FILES.pop()
        if outer:
            M.set_events(tool, 0)
            sys.argv = list(argv0)
        _SEEN.clear()
        M.restart_events()
    for p in files:
        try:
            d = ("file", _rel(p), _file_sha(p))
        except OSError:
            continue
        deps.add(d)
        for s in _ACTIVE:
            s.add(d)
    for s in _ACTIVE:  # 外側の記録にも足す(_on_start は記録中の全部に足しているが、ファイルは終わってから)
        s.update(deps)
    return deps, out


# ---------------------------------------------------------------- 依存が今も同じか

_VALID = {}


_BY_STEM = None


def _find_module_file(modname):
    """cad/・src/ の下で、名前が modname の .py がただ 1 つならその場所(2 つ以上・無ければ None)。"""
    global _BY_STEM
    if _BY_STEM is None:
        _BY_STEM = {}
        for base in (ROOT / "cad", ROOT / "src"):
            for f in base.rglob("*.py"):
                _BY_STEM.setdefault(f.stem, []).append(f)
    fs = _BY_STEM.get(modname.split(".")[-1], [])
    return fs[0] if len(fs) == 1 and "." not in modname else None


def _import_for_check(modname):
    """依存の判定のためにモジュールを読む。import のパスに無ければ(借りる前・ほかのモジュールがパスを足す前の新しいプロセス)、
    cad/・src/ の下の同じ名前のただ 1 つの .py をそのフォルダごとパスの後ろに足して読む(2026-12-21。finger_hook・brace_core が
    判定のときに引けず、毎回作り直しになっていた)。"""
    try:
        return importlib.import_module(modname)
    except ModuleNotFoundError as ex:
        if ex.name != modname:
            raise
        f = _find_module_file(modname)
        if f is None:
            raise
        if str(f.parent) not in sys.path:
            sys.path.append(str(f.parent))
        return importlib.import_module(modname)


def _resolve(modname, attr):
    m = sys.modules.get(modname)
    if m is None:
        m = _import_for_check(modname)
    v = m
    for a in attr.split("."):
        v = getattr(v, a)
    return v


def _dep_ok(d) -> bool:
    k = ("dep",) + tuple(d)
    hit = _VALID.get(k)
    if hit is not None:
        return hit
    kind = d[0]
    try:
        if kind == "fn":
            ok = _fn_hash(str(ROOT / d[1]) if not os.path.isabs(d[1]) else d[1], d[2]) == d[3]
        elif kind == "val":
            try:
                v = _resolve(d[1], d[2])
            except (ImportError, AttributeError) as ex:
                _unresolved(d[1], d[2], ex)
                raise
            ok = _simple(v) and _sh(v) == d[3]
        elif kind == "file":
            p = str(ROOT / d[1]) if not os.path.isabs(d[1]) else d[1]
            ok = os.path.exists(p) and _file_sha(p) == d[2]
        elif kind == "argv":
            a = list(sys.argv)
            present = d[1] in a
            v = a[a.index(d[1]) + 1] if present and a.index(d[1]) + 1 < len(a) else None
            ok = present == d[2] and v == d[3]
        else:
            ok = False
    except Exception:  # noqa: BLE001
        ok = False
    if kind != "argv":
        _VALID[k] = ok
    return ok


SUMMARY = {"hit": 0, "built": [], "reasons": {}, "unresolved": []}  # このプロセスの当たり外れ(summary())


def _unresolved(mod, attr, ex):
    k = f"{mod}.{attr}"
    if k in SUMMARY["unresolved"]:
        return
    SUMMARY["unresolved"].append(k)
    print(f"[shape_cache] 警告: 依存の値 {k} を引けない({type(ex).__name__}: {ex})。このままだと毎回作り直しになる。"
          "借りたモジュールを sys.modules から消していないか・import のパスを外していないか・同じ名前のモジュールが別にないか"
          "(.claude/skills/claude_cad_general/references/speedup.md の 6)", file=sys.stderr, flush=True)


def summary():
    """このプロセスで cached・memo_value が当たった数、作った tag、作り直した理由(tag → 変わった依存)、引けなかった依存。"""
    return {"hit": SUMMARY["hit"], "built": list(SUMMARY["built"]), "reasons": dict(SUMMARY["reasons"]), "unresolved": list(SUMMARY["unresolved"])}


def _first_bad(deps):
    for d in deps:
        if not _dep_ok(d):
            return d
    return None


# ---------------------------------------------------------------- 保存・読み込み

def _pack(x, d, cnt):
    from build123d import export_brep

    if isinstance(x, dict):
        return {"dict": [[k, _pack(v, d, cnt)] for k, v in x.items()]}
    if isinstance(x, (list, tuple)):
        return {"tuple" if isinstance(x, tuple) else "list": [_pack(v, d, cnt) for v in x]}
    if isinstance(x, (int, float, str, bool)) or x is None:
        return {"val": x}
    cnt[0] += 1
    name = f"s{cnt[0]}.brep"
    export_brep(x, str(d / name))
    return {"shape": name}


def _unpack(t, d):
    (k, v), = t.items()
    if k == "dict":
        return {a: _unpack(b, d) for a, b in v}
    if k in ("list", "tuple"):
        r = [_unpack(b, d) for b in v]
        return tuple(r) if k == "tuple" else r
    if k == "val":
        return v
    return _load_shape(d / v)


def _load_shape(path):
    """BinTools(バイナリ)の兄弟ファイル(.bin)があればそれを読む(テキストの BRep より桁違いに速い)。なければ BRep を読んで .bin も作る。"""
    from build123d import Shape, import_brep
    from OCP.BinTools import BinTools
    from OCP.TopoDS import TopoDS_Shape

    binp = path.with_suffix(".bin")
    if binp.exists():
        sh = TopoDS_Shape()
        BinTools.Read_s(sh, str(binp))
        return Shape.cast(sh)
    sh = import_brep(str(path))
    try:
        BinTools.Write_s(sh.wrapped, str(binp))
    except Exception:  # noqa: BLE001
        pass
    return sh


def _map_shapes(x, f):
    if isinstance(x, dict):
        return {k: _map_shapes(v, f) for k, v in x.items()}
    if isinstance(x, (list, tuple)):
        r = [_map_shapes(v, f) for v in x]
        return tuple(r) if isinstance(x, tuple) else r
    if _is_shape(x):
        return f(x)
    return x


def _move(M):
    from build123d import Location
    from OCP.gp import gp_Trsf

    tr = gp_Trsf()
    tr.SetValues(*[float(M[i][j]) for i in range(3) for j in range(4)])
    loc = Location(tr)
    return lambda s: s.moved(loc)


def _signature(x):
    out = []

    def f(s):
        bb = s.bounding_box(optimal=False)
        vol = sum(v.volume for v in s.solids()) if s.solids() else 0.0
        out.append((round(bb.min.X, 3), round(bb.min.Y, 3), round(bb.min.Z, 3), round(bb.max.X, 3), round(bb.max.Y, 3), round(bb.max.Z, 3), round(vol, 3)))
        return s

    _map_shapes(x, f)
    return out


def _entries(d):
    if not d.is_dir():
        return []
    es = [e for e in d.iterdir() if (e / "meta.json").exists()]
    return sorted(es, key=lambda e: (e / "meta.json").stat().st_mtime, reverse=True)


def _store(d, deps, write):
    eh = hashlib.sha1(json.dumps(sorted(map(list, deps))).encode()).hexdigest()[:12]
    e = d / f"e{eh}"
    try:
        e.mkdir(parents=True, exist_ok=True)
        meta = write(e)
        meta["deps"] = sorted(map(list, deps))
        meta["saved_at"] = time.time()
        (e / "meta.json").write_text(json.dumps(meta, ensure_ascii=False), encoding="utf-8")
        import shutil

        for old in _entries(d)[KEEP:]:
            shutil.rmtree(old, ignore_errors=True)
    except OSError as ex:
        print(f"キャッシュに書けない: {ex}", file=sys.stderr)


_LOG = os.environ.get("SHAPE_CACHE_LOG")


def _log(msg):
    if _LOG:
        print(f"[shape_cache] {msg}", flush=True)


def _key0(tag, params, fn, frame):
    s = f"{tag}|{_vhash(params, frame)}|{_closure_hash(fn, frame) if hasattr(fn, '__code__') else ''}|{'frame' if frame is not None else ''}"
    return hashlib.sha1(s.encode()).hexdigest()[:16]


def cached(tag, params, root_file, builder, frame=None):  # noqa: ARG001  root_file は互換のため
    import numpy as np

    d = CACHE2 / f"{tag}_{_key0(tag, params, builder, frame)}"
    if not os.environ.get("NO_SHAPE_CACHE"):
        for e in _entries(d):
            meta = json.loads((e / "meta.json").read_text(encoding="utf-8"))
            deps = [tuple(x) for x in meta["deps"]]
            bad = _first_bad(deps)
            if bad is not None:
                _log(f"{tag}: {e.name} は使えない({bad[:3]} が変わった)")
                SUMMARY["reasons"].setdefault(tag, str(bad[:3]))
                continue
            for s in _ACTIVE:
                s.update(deps)
            out = _unpack(meta["tree"], e)
            if frame is not None:
                out = _map_shapes(out, _move(np.asarray(frame, float)))
            if os.environ.get("SHAPE_CACHE_VERIFY"):
                _, fresh = _traced(builder)
                if _signature(fresh) != _signature(out):
                    print(f"[shape_cache] VERIFY MISMATCH {tag} ({e.name}): 覚えた形と作り直した形が違う", file=sys.stderr, flush=True)
            _log(f"{tag}: 当たり({e.name})")
            SUMMARY["hit"] += 1
            return out
    _log(f"{tag}: 作る({d.name})")
    SUMMARY["built"].append(tag)
    deps, out = _traced(builder)

    saved = []

    def write(e):
        loc = out if frame is None else _map_shapes(out, _move(np.linalg.inv(np.asarray(frame, float))))
        meta = {"tree": _pack(loc, e, [0])}
        saved.append((meta, e))
        return meta

    _store(d, deps, write)
    if saved:  # 覚えたものを読み直して返す(作った直後と、次に読んだときで、形のバイト列(指紋)が同じになるように)
        meta, e = saved[0]
        out = _unpack(meta["tree"], e)
        if frame is not None:
            out = _map_shapes(out, _move(np.asarray(frame, float)))
    return out


def memo_value(tag, params, root_file, fn):  # noqa: ARG001
    """純粋な計算(数値・配列を返す)の結果を、条件と、実際に使った関数・値・ファイルが同じなら、計算せずにディスクから読む。"""
    d = CACHE2 / f"memo_{tag}_{_key0(tag, params, fn, None)}"
    if not os.environ.get("NO_SHAPE_CACHE"):
        for e in _entries(d):
            meta = json.loads((e / "meta.json").read_text(encoding="utf-8"))
            deps = [tuple(x) for x in meta["deps"]]
            bad = _first_bad(deps)
            if bad is not None:
                _log(f"memo {tag}: {e.name} は使えない({bad[:3]} が変わった)")
                SUMMARY["reasons"].setdefault(f"memo {tag}", str(bad[:3]))
                continue
            for s in _ACTIVE:
                s.update(deps)
            _log(f"memo {tag}: 当たり({e.name})")
            SUMMARY["hit"] += 1
            return pickle.loads((e / "value.pkl").read_bytes())
    _log(f"memo {tag}: 計算する")
    SUMMARY["built"].append(f"memo {tag}")
    deps, v = _traced(fn)

    def write(e):
        (e / "value.pkl").write_bytes(pickle.dumps(v))
        return {}

    _store(d, deps, write)
    return v


def _deco(kind, tag):
    import functools

    def deco(fn):
        t = tag or f"{fn.__module__}.{fn.__qualname__}"

        @functools.wraps(fn)
        def wrapper(*args, **kwargs):
            params = [list(args), sorted(kwargs.items())]
            b = functools.partial(fn, *args, **kwargs)
            return cached(t, params, None, b) if kind == "part" else memo_value(t, params, None, b)

        wrapper.uncached = fn
        return wrapper

    return deco


def part(tag=None):
    """部品を作る関数をまるごと cached で包むデコレータ(2026-12-21)。引数(形は指紋)と、中で実際に使った関数・値・ファイルで当たり外れを決める。
    位置を決めるための芯線の点取り・最適化も関数の中に書けば、当たったときは何もしない。返すのは形か、形の dict・list・tuple。

        @part("horner_f4_bell_brace")
        def f4_bell_brace():
            ...  # 点取り・探索・形づくり、全部ここ

    tag を省くと「モジュール名.関数名」。モジュールはスクリプトとして直接実行しない(__main__ になると依存の名前が変わる)。"""
    return _deco("part", tag)


def memo(tag=None):
    """数値・配列を返す純粋な計算をまるごと memo_value で包むデコレータ(置き方の行列・最適化の解など)。"""
    return _deco("memo", tag)


# ---- 形の幾何計算のキャッシュ(import しただけで有効になる)----------------------------
# 最短距離(distance_to)は、2 つの形の「位置を除いた指紋」と「相対的な位置」で覚える。一緒に動いた 2 つの形は測り直さない。
_DIST = {}
_DIST_FILE = CACHE / "geom_distance_rel.txt"
_STATS = {"hit": 0, "miss": 0}


def _load_dist():
    if _DIST_FILE.exists():
        for line in _DIST_FILE.read_text(encoding="utf-8").splitlines():
            p = line.split()
            if len(p) == 2:
                _DIST[p[0]] = float(p[1])
    _DIST["_loaded"] = True


def _dist_key(a, b):
    import numpy as np

    fa, fb = geom_fingerprint(a), geom_fingerprint(b)
    la, lb = _loc_matrix(a), _loc_matrix(b)
    if fa > fb:
        fa, fb, la, lb = fb, fa, lb, la
    rel = np.linalg.inv(la) @ lb
    return hashlib.sha1(f"{fa}|{fb}|{_round_mat(rel, 7).tobytes().hex()}".encode()).hexdigest()[:24]


def install_geometry_cache():
    """build123d の Shape.distance_to(形どうし)・長さ・三角形分割をキャッシュ付きにする。"""
    from build123d.topology.shape_core import Shape

    if getattr(Shape, "_horn_cached", False) or os.environ.get("NO_SHAPE_CACHE"):
        return
    orig = Shape.distance_to

    def distance_to(self, other):
        if not isinstance(other, Shape) or self._wrapped is None or not other:
            return orig(self, other)
        if "_loaded" not in _DIST:
            _load_dist()
        k = _dist_key(self, other)
        v = _DIST.get(k)
        if v is not None:
            _STATS["hit"] += 1
            return v
        _STATS["miss"] += 1
        v = orig(self, other)
        _DIST[k] = v
        try:
            CACHE.mkdir(parents=True, exist_ok=True)
            with open(_DIST_FILE, "a", encoding="utf-8") as f:
                f.write(f"{k} {v!r}\n")
        except OSError:
            pass
        return v

    Shape.distance_to = distance_to
    Shape._horn_cached = True

    # 辺・ワイヤの長さ(Mixin1D.length)も、同じ形(TShape + 位置 + 向きが同じ)なら 1 度だけ測る
    from build123d.topology.one_d import Mixin1D

    orig_len = Mixin1D.length.fget
    memo = {}

    def length(self):
        k = hash(self.wrapped)
        hit = memo.get(k)
        if hit is not None:
            return hit[1]
        v = orig_len(self)
        memo[k] = (self.wrapped, v)
        return v

    Mixin1D.length = property(length)

    # Edge.param_at(弧長の割合 → 曲線の媒介変数)は、呼ぶたびに曲線の全長(GCPnts_AbscissaPoint.Length_s)を積分し直す。
    # Wire.position_at もこれを使う(曲面への貼り付けの断面線で 1 万回以上)。全長は辺ごとに 1 度だけ求める(2026-12-08。値は同じ、1.7 倍速い)
    from build123d.topology.one_d import Edge
    from OCP.GCPnts import GCPnts_AbscissaPoint

    len_memo = {}

    def _abscissa(shape, curve, frac):
        """辺の全長の割合 frac の点の媒介変数(build123d と同じく始点から)。全長は辺ごとに 1 度だけ求める。"""
        k = hash(shape)
        hit = len_memo.get(k)
        if hit is None or not hit[0].IsSame(shape):
            if len(len_memo) > 20000:
                len_memo.clear()
            hit = (shape, GCPnts_AbscissaPoint.Length_s(curve))
            len_memo[k] = hit
        return GCPnts_AbscissaPoint(curve, hit[1] * frac, curve.FirstParameter()).Parameter()

    def param_at(self, position):
        return _abscissa(self.wrapped, self.geom_adaptor(), position)

    Edge.param_at = param_at

    # Edge.position_at・tangent_at が使う Edge._occt_param_at も同じ(全長を毎回積分する)。build123d の今の実装と同じ式で、全長だけ覚える。
    # build123d が変わって式が違えば差し替えない(値が変わらないように)
    import inspect

    from build123d import PositionMode

    src = inspect.getsource(Edge._occt_param_at)
    expect = ("length = GCPnts_AbscissaPoint.Length_s(comp_curve)", "position = 1 - position", "position = self.length - position",
              "value = position / self.length", "comp_curve, length * value, comp_curve.FirstParameter()")
    if all(x in src for x in expect):
        def _occt_param_at(self, position, position_mode=PositionMode.PARAMETER):
            comp_curve = self.geom_adaptor()
            if position_mode == PositionMode.PARAMETER:
                if not self.is_forward:
                    position = 1 - position
                value = position
            else:
                if not self.is_forward:
                    position = self.length - position
                value = position / self.length
            occt_param = _abscissa(self.wrapped, comp_curve, value)
            return comp_curve, occt_param, self.is_forward

        Edge._occt_param_at = _occt_param_at

    # 三角形分割(Shape.tessellate)は、形の指紋(位置を含む)+ 許容差ごとにディスクに覚える
    orig_tess = Shape.tessellate
    tdir = CACHE / "tess"

    def tessellate(self, tolerance, angular_tolerance=0.1):
        import numpy as np
        from build123d import Vector

        key = hashlib.sha1(f"{fingerprint(self)}|{tolerance!r}|{angular_tolerance!r}".encode()).hexdigest()[:24]
        f = tdir / f"{key}.npz"
        if f.exists():
            z = np.load(f)
            return [Vector(*row) for row in z["v"].tolist()], [tuple(r) for r in z["t"].tolist()]
        v, t = orig_tess(self, tolerance, angular_tolerance)
        try:
            tdir.mkdir(parents=True, exist_ok=True)
            np.savez(f, v=np.array([[q.X, q.Y, q.Z] for q in v]).reshape(-1, 3), t=np.array(t, dtype=np.int64).reshape(-1, 3))
        except OSError:
            pass
        return v, t

    Shape.tessellate = tessellate


try:
    install_geometry_cache()
except Exception as e:  # noqa: BLE001  build123d が読めない環境でも shape_cache 自体は使えるように
    print(f"geometry cache not installed: {e}", file=sys.stderr)


_T0 = [None, None]


def phase(name):
    """OCP_TIMING=1(または --timing)のとき、前の phase からの経過秒を出す。"""
    if not os.environ.get("OCP_TIMING") and "--timing" not in sys.argv:
        return
    now = time.time()
    if _T0[0] is None:
        _T0[0] = _T0[1] = now
    print(f"[timing] +{now - _T0[1]:6.2f}s (total {now - _T0[0]:6.2f}s) {name}", flush=True)
    _T0[1] = now


# ---------------------------------------------------------------- 依存の一覧・無効なエントリ

def _cli(argv):
    """deps [tag]: エントリごとの依存を出す。stale [tag]: 今のコード・値・ファイルで無効になるエントリと、その理由。
    model202611 のモジュールを読めるよう、model_paths の import パスを使う。"""
    sys.path.insert(0, str(ROOT / "cad" / "model202611"))
    try:
        import model_paths

        model_paths.add()
    except ImportError:
        pass
    cmd = argv[0] if argv else "stale"
    tag = argv[1] if len(argv) > 1 else ""
    n_ok = n_bad = 0
    for d in sorted(CACHE2.glob(f"*{tag}*")):
        for e in _entries(d):
            meta = json.loads((e / "meta.json").read_text(encoding="utf-8"))
            deps = [tuple(x) for x in meta["deps"]]
            if cmd == "deps":
                print(f"== {d.name}/{e.name}: {len(deps)} 件")
                for x in deps:
                    print("   ", *x)
            else:
                bad = [x for x in deps if x[0] != "argv" and not _dep_ok(x)]
                if bad:
                    n_bad += 1
                    print(f"無効 {d.name}/{e.name}: " + "; ".join(" ".join(map(str, b[:3])) for b in bad[:5]))
                else:
                    n_ok += 1
    if cmd != "deps":
        print(f"有効 {n_ok}、無効 {n_bad}")


if __name__ == "__main__":
    _cli(sys.argv[1:])
