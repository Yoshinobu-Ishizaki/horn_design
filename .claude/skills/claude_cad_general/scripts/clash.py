"""部品どうしの干渉(重なり・接触・離れ)を速く調べる。

表示の記録(`output/viewer_registry/` と同じ形: index.json + 部品ごとの .brep)を読み、組ごとに 3 段で調べる
(CAD の干渉チェックと同じ流れ: 大まかな絞り込み → 近似の形で距離 → 疑わしい組だけ元の曲面で正確に)。

  1. 外形の範囲(bbox)が NEAR より離れている組は飛ばす。
  2. 近似の形で距離の下限を出す。部品ごとの近似の形は次のどちらか(ディスクに覚える。キーは .brep の中身の SHA-1):
     - 管(名前が *_wall で *_centerline があり、外径が一定のもの): 芯線の上の点列と外半径。管はこの「芯線 + 半径」の
       カプセルの中に入るので、距離の下限になる(芯線どうし・芯線と点の最短距離 − 半径)。管の三角形分割は作らない
       (掃引した B スプラインの管は、三角形分割が非常に重い)。
     - それ以外: 三角形分割(OCCT の BRepMesh、並列)。2 つの外形の範囲が重なる箱にかかる三角形だけに間隔 H で点を打つ。
     距離の概算 d~ が NEAR を超える組は「離れ」(本当の距離は d~ − 2·(H + DEFLECTION) 以上)。一方が他方(三角形分割)の
     中にすっぽり入る場合は面が近づかないので、半直線の交点の偶奇でも確かめる。
  3. 近い組は、元の曲面で正確に(BRepExtrema の距離、ブーリアンの共通部分の体積)。並列(WORKERS)。
     (三角形分割どうしのブーリアン(manifold3d)で重なりを決めるのは試してやめた(2026-12-06): 面が接する組(座とベル、
     中管と外管、桂と管)で、分割の違いから数〜数十 mm³ の偽の重なりが出る。)
  結果は組ごとに、2 つの .brep の中身の SHA-1 をキーにして output/cache/clash/ に覚える。形が同じ組は計算しない。

    uv run python -m bope_claude_cad.clash DIR [--base BASE_DIR] [--out result.json] [--workers 4]
--base を付けると、BASE_DIR と比べて形が変わった部品(と無くなった部品)を出し、変わった部品を含む組だけを調べ、
同じ組を BASE_DIR でも調べて「新しく出た / 前から」を分ける。
"""

from __future__ import annotations

import hashlib
import json
import math
import sys
import time
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import numpy as np

H = 0.5  # 三角形の上の点の間隔 (mm)
DEFLECTION = 0.1  # 三角形分割のたわみ (mm)
ANGLE = 0.5  # 三角形分割の角度の許容 (rad)
CL_STEP = 0.25  # 管の芯線の点の間隔 (mm)
NEAR = 1.8  # 概算の距離がこれ以下の組だけ正確に調べる(三角形分割どうしの誤差は 2·(H + DEFLECTION) = 1.2 以下 → 概算で離れなら 0.6 以上離れている)
OVERLAP_VOL = 1e-3  # 正確な計算で、共通部分の体積がこれを超えたら「重なり」(mm³)
TOUCH = 1e-4  # 距離がこれ以下なら「接触」
WORKERS = 4
VERSION = 3  # 判定の決まりを変えたら上げる(組の結果のキャッシュのキーに入る)
T0 = time.time()


def log(msg: str) -> None:
    print(f"[{time.time() - T0:6.0f}s] {msg}", flush=True)


def _root() -> Path:
    here = Path(__file__).resolve()
    for d in here.parents:
        if (d / "pyproject.toml").is_file() or (d / ".git").exists():
            return d
    return here.parent


CACHE = _root() / "output" / "cache" / "clash"
PROXY_CACHE = _root() / "output" / "cache" / "clash_proxy"
GKEY_CACHE = _root() / "output" / "cache" / "clash_gkey"


def load_index(d: Path) -> dict[str, Path]:
    idx = json.loads((d / "index.json").read_text(encoding="utf-8"))["parts"]
    return {n: d / v["file"] for n, v in idx.items()}


def geom_key(shape):
    """(位置(いちばん外の Location)を除いた形の SHA-1, その位置の 4×4 行列のリスト)。"""
    import io

    from OCP.BinTools import BinTools, BinTools_FormatVersion
    from OCP.TopLoc import TopLoc_Location

    buf = io.BytesIO()
    BinTools.Write_s(shape.wrapped.Located(TopLoc_Location()), buf, False, False, BinTools_FormatVersion.BinTools_FormatVersion_CURRENT)
    t = shape.wrapped.Location().Transformation()
    M = [[t.Value(i, j) for j in range(1, 5)] for i in range(1, 4)] + [[0.0, 0.0, 0.0, 1.0]]
    return hashlib.sha1(buf.getvalue()).hexdigest(), M


def file_sha(p: Path) -> str:
    return hashlib.sha1(p.read_bytes()).hexdigest()


def _import(p: Path):
    from build123d import import_brep

    return import_brep(str(p))


# ---------- 近似の形 ----------

def brep_mesh(shape, defl=DEFLECTION, ang=ANGLE):
    """三角形分割(OCCT BRepMesh、並列)。戻り値: 頂点 V (n, 3)、三角形 F (m, 3)。面どうしの継ぎ目の頂点はまとめる。"""
    from OCP.BRep import BRep_Tool
    from OCP.BRepMesh import BRepMesh_IncrementalMesh
    from OCP.TopAbs import TopAbs_REVERSED
    from OCP.TopLoc import TopLoc_Location

    BRepMesh_IncrementalMesh(shape.wrapped, defl, False, ang, True)
    Vs, Fs, off = [], [], 0
    for face in shape.faces():
        f = face.wrapped
        loc = TopLoc_Location()
        tri = BRep_Tool.Triangulation_s(f, loc)
        if tri is not None:
            tr = loc.Transformation()
            V = np.empty((tri.NbNodes(), 3))
            for i in range(1, tri.NbNodes() + 1):
                p = tri.Node(i).Transformed(tr)
                V[i - 1] = (p.X(), p.Y(), p.Z())
            F = np.empty((tri.NbTriangles(), 3), dtype=np.int64)
            for i in range(1, tri.NbTriangles() + 1):
                F[i - 1] = tri.Triangle(i).Get()
            F -= 1
            if f.Orientation() == TopAbs_REVERSED:
                F = F[:, ::-1]
            Vs.append(V)
            Fs.append(F + off)
            off += len(V)
    if not Vs:
        return np.zeros((0, 3)), np.zeros((0, 3), dtype=np.int64)
    V, F = np.vstack(Vs), np.vstack(Fs)
    # 継ぎ目の頂点をまとめる(同じ辺の分割を共有するので座標は一致する)
    key = np.round(V / 1e-6).astype(np.int64)
    _, first, inv = np.unique(key, axis=0, return_index=True, return_inverse=True)
    return V[first], inv.reshape(-1)[F]


def tube_proxy(wall, centerline, tol=0.02):
    """外径が一定の管なら (芯線の点列, 外半径)、そうでなければ None。曲面(平面以外の面)の上の格子点と芯線の距離で決める。"""
    from scipy.spatial import cKDTree

    C = np.vstack([np.array([list(e.position_at(t)) for t in np.linspace(0, 1, max(2, int(math.ceil(e.length / CL_STEP)) + 1))])
                   for e in centerline.edges()])
    tree = cKDTree(C)
    face_max = []
    for f in wall.faces():
        if f.geom_type.name == "PLANE":
            continue
        P = np.array([list(f.position_at(u, v)) for u in np.linspace(0, 1, 7) for v in np.linspace(0, 1, 41)])
        face_max.append(float(tree.query(P)[0].max()))
    if not face_max:
        return None
    # 外径が一定: 外面と端の面(ドーナツ形)の最大はどれも外半径、内面の最大は内半径。最大の値が 2 つの塊に分かれ、
    # 外側の塊の幅が tol 以内なら一定とみなす(メンズールの管は最大が連続に変わるので外れる)
    fm = np.array(face_max)
    r_out = float(fm.max())
    outer = fm[fm > r_out - 0.2]
    if r_out - float(outer.min()) > tol:
        return None
    return C, r_out + CL_STEP**2 / (8 * r_out) + 1e-3  # 点列の間の弦の分だけ半径を少し大きく(下限を守る)


def _sample(mesh, lo, hi, h=H):
    """箱 [lo, hi] にかかる三角形だけを、間隔 h で点にする(頂点 + 三角形の中の格子点)。
    細長い三角形で点が増えすぎないよう、最長の辺と最短の辺が会う頂点から、その 2 辺に沿ってそれぞれの長さ / h で刻む
    (点の数は面積 / h² 程度)。"""
    V, F = mesh
    pts = [V[np.all((V >= lo) & (V <= hi), axis=1)]]
    if not len(F):
        return pts[0]
    A, B, C = V[F[:, 0]], V[F[:, 1]], V[F[:, 2]]
    tmin, tmax = np.minimum(np.minimum(A, B), C), np.maximum(np.maximum(A, B), C)
    m = np.all((tmax >= lo) & (tmin <= hi), axis=1)
    P3 = np.stack([A[m], B[m], C[m]], axis=1)  # (k, 3, 3)
    # 辺 i は頂点 i の向かい: 0 = BC, 1 = CA, 2 = AB
    E = np.stack([np.linalg.norm(P3[:, 2] - P3[:, 1], axis=1), np.linalg.norm(P3[:, 0] - P3[:, 2], axis=1),
                  np.linalg.norm(P3[:, 1] - P3[:, 0], axis=1)], axis=1)
    mid = np.argsort(E, axis=1)[:, 1]  # 中くらいの辺の向かいの頂点 = 最長と最短の辺が会う頂点
    r = np.arange(len(P3))
    P0, Q1, Q2 = P3[r, mid], P3[r, (mid + 1) % 3], P3[r, (mid + 2) % 3]
    n1 = np.maximum(1, np.ceil(np.linalg.norm(Q1 - P0, axis=1) / h)).astype(int)
    n2 = np.maximum(1, np.ceil(np.linalg.norm(Q2 - P0, axis=1) / h)).astype(int)
    for a, b in set(zip(n1.tolist(), n2.tolist())):
        k = (n1 == a) & (n2 == b)
        i, j = np.meshgrid(np.arange(a + 1) / a, np.arange(b + 1) / b, indexing="ij")
        keep = (i + j) <= 1 + 1e-12
        u, v = i[keep], j[keep]
        o, q1, q2 = P0[k], Q1[k], Q2[k]
        pts.append((o[:, None, :] + u[None, :, None] * (q1 - o)[:, None, :] + v[None, :, None] * (q2 - o)[:, None, :]).reshape(-1, 3))
    return np.vstack(pts)


def _inside(mesh, p) -> bool:
    """点 p がメッシュ(閉じたソリッドの三角形分割)の中にあるか。3 本の向きの半直線と三角形の交点の数の偶奇の多数決
    (Möller–Trumbore を numpy でまとめて)。B-rep の内外判定(BRepClass3d)は B スプラインの面で遅いので使わない。"""
    V, F = mesh
    if not len(F):
        return False
    A, B, C = V[F[:, 0]], V[F[:, 1]], V[F[:, 2]]
    votes = 0
    for d in (np.array([0.5773, 0.5774, 0.5773]), np.array([-0.2672, 0.8018, -0.5345]), np.array([0.8729, -0.2182, 0.4364])):
        e1, e2 = B - A, C - A
        q = np.cross(d, e2)
        det = np.einsum("ij,ij->i", e1, q)
        ok = np.abs(det) > 1e-12
        inv = np.where(ok, 1.0 / np.where(ok, det, 1.0), 0.0)
        t0 = p - A
        u = np.einsum("ij,ij->i", t0, q) * inv
        r = np.cross(t0, e1)
        v = (r @ d) * inv
        t = np.einsum("ij,ij->i", e2, r) * inv
        hit = ok & (u >= 0) & (v >= 0) & (u + v <= 1) & (t > 1e-9)
        votes += int(hit.sum()) % 2
    return votes >= 2


def _bb(shape):
    b = shape.bounding_box(optimal=False)
    return np.array([b.min.X, b.min.Y, b.min.Z]), np.array([b.max.X, b.max.Y, b.max.Z])


def bb_hit(A, B, m=NEAR):
    return bool(np.all(A[1] + m >= B[0]) and np.all(B[1] + m >= A[0]))


# ---------- 正確な計算(別のプロセス) ----------

def _exact(args):
    """(名前a, パスa, 名前b, パスb) → (組, 結果)。"""
    na, pa, nb, pb = args
    from OCP.BRepAlgoAPI import BRepAlgoAPI_Common
    from OCP.BRepGProp import BRepGProp
    from OCP.GProp import GProp_GProps

    a, b = _import(Path(pa)), _import(Path(pb))
    dist = a.distance_to(b)
    if dist > TOUCH:
        return (na, nb), ("離れ", round(dist, 4), "正確")
    op = BRepAlgoAPI_Common(a.wrapped, b.wrapped)
    g = GProp_GProps()
    BRepGProp.VolumeProperties_s(op.Shape(), g)
    v = g.Mass()
    return (na, nb), (("重なり", round(v, 4), "正確") if v > OVERLAP_VOL else ("接触", 0.0, "正確"))


# ---------- モデル ----------

class Model:
    """1 つの記録フォルダの部品(遅延読み込み。近似の形はディスクに覚える)。"""

    def __init__(self, d: Path):
        self.d = Path(d)
        self.files = load_index(self.d)
        self._shape, self._proxy, self._bb, self._sha, self._g = {}, {}, {}, {}, {}

    def shape(self, n):
        if n not in self._shape:
            self._shape[n] = _import(self.files[n])
        return self._shape[n]

    def is_solid(self, n):
        return bool(self.shape(n).solids())

    def bb(self, n):
        if n not in self._bb:
            self._bb[n] = _bb(self.shape(n))
        return self._bb[n]

    def sha(self, n):
        if n not in self._sha:
            self._sha[n] = file_sha(self.files[n])
        return self._sha[n]

    def gkey(self, n):
        """(位置を除いた形の指紋, 位置の 4×4)。ファイルの SHA ごとにディスクに覚える(読み込みを省く)。"""
        if n not in self._g:
            f = GKEY_CACHE / f"{self.sha(n)}.json"
            if f.exists():
                g = json.loads(f.read_text())
            else:
                g = geom_key(self.shape(n))
                GKEY_CACHE.mkdir(parents=True, exist_ok=True)
                f.write_text(json.dumps(g))
            self._g[n] = (g[0], np.array(g[1]))
        return self._g[n]

    def pair_key(self, a, b):
        """組のキー: 2 つの形の(位置を除いた)指紋と、a から見た b の位置。一緒に動いた組は同じキー。"""
        ga, La = self.gkey(a)
        gb, Lb = self.gkey(b)
        rel = np.round(np.linalg.inv(La) @ Lb, 7) + 0.0
        return hashlib.sha1(f"{ga}|{gb}|{rel.tobytes().hex()}|{VERSION}|{H}|{DEFLECTION}|{NEAR}".encode()).hexdigest()[:20]

    def proxy(self, n):
        """("tube", 芯線の点列, 外半径) か ("mesh", V, F)。"""
        if n in self._proxy:
            return self._proxy[n]
        cl = n[: -len("_wall")] + "_centerline" if n.endswith("_wall") else None
        key = f"{self.sha(n)}_{self.sha(cl) if cl in self.files else ''}_{DEFLECTION}_{ANGLE}_{CL_STEP}"
        f = PROXY_CACHE / f"{hashlib.sha1(key.encode()).hexdigest()[:20]}.npz"
        if f.exists():
            z = np.load(f)
            p = ("tube", z["C"], float(z["r"])) if "C" in z else ("mesh", z["V"], z["F"])
        else:
            PROXY_CACHE.mkdir(parents=True, exist_ok=True)
            t = tube_proxy(self.shape(n), self.shape(cl)) if cl in self.files else None
            if t is not None:
                p = ("tube", t[0], t[1])
                np.savez(f, C=t[0], r=t[1])
            else:
                V, F = brep_mesh(self.shape(n))
                p = ("mesh", V, F)
                np.savez(f, V=V, F=F)
        self._proxy[n] = p
        return p

    def points(self, n, lo, hi):
        """箱 [lo, hi] の近くの点と、点から形の表面までの「半径」(管は外半径、三角形分割は 0)。"""
        p = self.proxy(n)
        if p[0] == "tube":
            C, r = p[1], p[2]
            return C[np.all((C >= lo - r) & (C <= hi + r), axis=1)], r
        return _sample((p[1], p[2]), lo, hi), 0.0


def check(model: Model, pairs, workers=WORKERS, label=""):
    """組 [(a, b), ...] を調べる。戻り値 {(a, b): (種類, 値, 方法)}。"""
    from scipy.spatial import cKDTree

    CACHE.mkdir(parents=True, exist_ok=True)
    res, todo = {}, []
    n_cache = n_far = 0
    for k, (a, b) in enumerate(pairs):
        key = model.pair_key(a, b)
        cf = CACHE / f"{key}.json"
        if cf.exists():
            res[(a, b)] = tuple(json.loads(cf.read_text()))
            n_cache += 1
            continue
        A, B = model.bb(a), model.bb(b)
        r = None
        if not bb_hit(A, B):
            r = ("離れ", None, "範囲")
        else:
            lo, hi = np.maximum(A[0], B[0]) - NEAR, np.minimum(A[1], B[1]) + NEAR
            sa, ra = model.points(a, lo, hi)
            sb, rb = model.points(b, lo, hi)
            d_ = float(cKDTree(sb).query(sa)[0].min()) - ra - rb if len(sa) and len(sb) else math.inf
            near = d_ <= NEAR
            if not near:  # 面が近づかない: 一方が他方(三角形分割)の中にすっぽり入っていないか
                for x, y, X, Y in ((a, b, A, B), (b, a, B, A)):
                    py = model.proxy(y)
                    if py[0] == "mesh" and np.all(X[0] >= Y[0]) and np.all(X[1] <= Y[1]):
                        px = model.proxy(x)
                        q = px[1][0] if px[0] == "tube" else px[1][0]
                        if _inside((py[1], py[2]), q):
                            near = True
            if not near:
                r = ("離れ", round(d_, 2) if math.isfinite(d_) else None, "概算")
                n_far += 1
        if r is None:
            todo.append((a, b, key))
        else:
            res[(a, b)] = r
            cf.write_text(json.dumps(r, ensure_ascii=False))
        if (k + 1) % 50 == 0:
            log(f"PROGRESS {label} ふるい分け {k + 1}/{len(pairs)}(キャッシュ {n_cache}、概算で離れ {n_far}、正確に計算へ {len(todo)})")
    log(f"PROGRESS {label} ふるい分け 完了 {len(pairs)} 組: キャッシュ {n_cache}、概算で離れ {n_far}、正確に計算 {len(todo)} 組")
    keys = {(a, b): key for a, b, key in todo}
    if todo:
        with ProcessPoolExecutor(max_workers=workers) as ex:
            jobs = [(a, str(model.files[a]), b, str(model.files[b])) for a, b, _ in todo]
            for k, (ab, r) in enumerate(ex.map(_exact, jobs, chunksize=1)):
                res[ab] = r
                (CACHE / f"{keys[ab]}.json").write_text(json.dumps(r, ensure_ascii=False))
                if (k + 1) % 10 == 0 or k + 1 == len(todo):
                    log(f"PROGRESS {label} 正確な計算 {k + 1}/{len(todo)}")
    return res


def changed_parts(new: Model, base: Model, tol=1e-4):
    """形が変わった部品(base に無いものも含む)と、無くなった部品。"""
    ch = []
    for n in new.files:
        if n not in base.files:
            ch.append(n)
        elif new.sha(n) != base.sha(n):
            A, B = new.bb(n), base.bb(n)
            if max(np.abs(A[0] - B[0]).max(), np.abs(A[1] - B[1]).max()) > tol or abs(_size(new.shape(n)) - _size(base.shape(n))) > tol:
                ch.append(n)
    return sorted(ch), sorted(n for n in base.files if n not in new.files)


def _size(s):
    return sum(x.volume for x in s.solids()) if s.solids() else getattr(s, "length", 0.0)


def pairs_with(model: Model, names, among=None):
    """names の各部品(ソリッド)と、ほかの全ソリッドの組(外形の範囲が NEAR 以内のもの)。"""
    sol = [n for n in (among or model.files) if model.is_solid(n)]
    out = set()
    for a in names:
        if a not in sol:
            continue
        for b in sol:
            if b != a and bb_hit(model.bb(a), model.bb(b)):
                out.add(tuple(sorted((a, b))))
    return sorted(out)


def main(argv=None):
    argv = list(sys.argv[1:] if argv is None else argv)
    arg = lambda k, d=None: argv[argv.index(k) + 1] if k in argv else d  # noqa: E731
    new = Model(Path(argv[0]))
    workers = int(arg("--workers", WORKERS))
    if "--base" in argv:
        base = Model(Path(arg("--base")))
        ch, rm = changed_parts(new, base)
        log(f"PROGRESS 変わった部品 {len(ch)}、無くなった部品 {len(rm)}")
        ps = pairs_with(new, ch)
        log(f"PROGRESS 調べる組 {len(ps)}")
        rn = check(new, ps, workers, "変更後")
        rb = check(base, [p for p in ps if p[0] in base.files and p[1] in base.files], workers, "変更前")
        out = dict(changed=ch, removed=rm, new={" | ".join(k): v for k, v in rn.items()}, base={" | ".join(k): v for k, v in rb.items()})
        for k, v in sorted(rn.items()):
            b = rb.get(k)
            if v[0] == "重なり":
                print("重なり", " | ".join(k), v[1], v[2], "(前から)" if b and b[0] == "重なり" else "(新しく出た)", f"変更前 {b}")
            elif b and b[0] in ("重なり", "接触") and v[0] == "離れ":
                print(f"{b[0]}が離れた", " | ".join(k), v)
            elif b and b[0] == "離れ" and v[0] == "接触":
                print("離れていたのが接触", " | ".join(k))
    else:
        sol = [n for n in new.files if new.is_solid(n)]
        ps = [(a, b) for i, a in enumerate(sol) for b in sol[i + 1:] if bb_hit(new.bb(a), new.bb(b))]
        log(f"PROGRESS 調べる組 {len(ps)}")
        rn = check(new, ps, workers, "全体")
        out = dict(result={" | ".join(k): v for k, v in rn.items()})
        for k, v in sorted(rn.items()):
            if v[0] == "重なり":
                print("重なり", " | ".join(k), v[1], v[2])
    if arg("--out"):
        Path(arg("--out")).write_text(json.dumps(out, ensure_ascii=False, indent=1))


if __name__ == "__main__":
    main()
