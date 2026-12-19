"""model202611 に、model_a103 の部品を差し替えるための形を作る(2026-12-19 ユーザー指示「model202611について、1-3レバーや回転子などを
a103のものに差し替え。F,Bb第3抜差も差し替え」「吹込み管に水抜きもつける。水抜きはBb迂回のU字管にもつける」)。

a103 のスクリプト(cad/model_a103/ocp)は、model202611 の組立のスクリプトと同じ名前のモジュール(mouthpipe など)を持つので、
組立とは別のプロセスで動かす(a103_parts.py が呼ぶ)。入力: 組立の形の BREP を置いたフォルダ(mouthpipe_wall・mouthpipe_centerline・
bb34_U_wall・bb34_U_centerline)と params.json(x_end: U の先の直管の端の x、od: U の外径)。出力: 同じフォルダの out/<名前>.brep と out/names.json。

    uv run python cad/model202611/valve_assy/a103_parts/ocp/a103_export.py <フォルダ>
"""

from __future__ import annotations

import json
import math
import sys
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[5]
sys.path.insert(0, str(ROOT / "cad/model_a103/ocp"))
sys.path.insert(0, str(ROOT / "cad/model_a103/mouthpipe_assy/ocp"))

import valve_layout as VL  # noqa: E402

for _p in ("cad/lever/ocp", "cad/lever_holder/ocp", "cad/lever_base/ocp", "cad/lever_bearing/ocp", "cad/rotor/ocp", "cad/tubes/ocp"):
    sys.path.insert(1, str(ROOT / _p))  # a103 の組立が先に足しておくパス(cad の共通部品。a103 の ocp より後ろ)
sys.path.append(str(ROOT / "cad/model202611/body_assy/mouthpipe/ocp"))  # mouthpipe_try(吹込管の内径)。後ろに足す(a103 の mouthpipe を隠さない)

RISE_DEG = 20.0  # 構えた姿勢: 吹込管の入口の直線がマウスピースへ向かって 20° 上がる(2026-12-19 ユーザー指示)
CORK_T = 4.0  # 水抜きのゴム(コルク)の厚さ: a103 の 3 から +1、皿もその分下げる(2026-12-19 ユーザー指示「水抜きゴムの厚さを1mm増やして高さを稼ぐ」)


def gravity(mp_centerline):
    """重力の向き(2026-12-19 ユーザー指示「吹込み管のマウスピース側の直線がマウスピースに向かって20度で上がる向きにした時に真下(ベル側へ向かう)」):
    楽器の面(XY)の中の向き g で、入口の直線の向き t(マウスピースへ)について −t·g = sin 20°。2 つの解のうちベルの側(−Y 側)。"""
    t = np.array(tuple(mp_centerline.tangent_at(1.0)))
    # g = (cos a, sin a, 0): −(tx cos a + ty sin a) = s → R cos(a − φ) = −s
    s, R, phi = math.sin(math.radians(RISE_DEG)), math.hypot(t[0], t[1]), math.atan2(t[1], t[0])
    gs = [np.array([math.cos(phi + k * math.acos(-s / R)), math.sin(phi + k * math.acos(-s / R)), 0.0]) for k in (1, -1)]
    return min(gs, key=lambda g: g[1])


def bb34_water_key(u_wall, u_cl, g, x_end, od, target_h):
    """bb34 の U に、吹込管と同じ水抜きを付ける。
    位置: 一番低い所(重力 g の向きに一番進んだ芯線の点)。水抜き台の高さ(垂線 H)は、レバー管を臼に近づけて吹込管の水抜きと同じ target_h にする
    (中央へ寄せても 9.30 → 8.60 までしか下がらなかった。2026-12-19)。
    単独の姿勢: 原点 = その点、+X = 芯線の向き(レバーは −X、U の曲がりを枝管の側へ。XY で見て吹込管の水抜きと同じ側、2026-12-19 ユーザー指示「向きが逆」)、
    +Y = U の面の中で曲がりの内側(一番低い所では上)、水抜きの孔は −Y(曲がりの外側)。芯線は U の後に、x = X_END まで続く直管をつなぐ。
    台座は U の曲がりの外面に巻く。"""
    import mouthpipe_assy as MA
    from build123d import Edge, Location, Plane, PositionMode, Vector, Wire

    e1 = u_cl.position_at(1.0)
    w = Wire(list(u_cl.edges()) + [Edge.make_line(e1, Vector(x_end, e1.Y, e1.Z))])
    pos = lambda s: np.array(tuple(w.position_at(s, position_mode=PositionMode.LENGTH)))  # noqa: E731
    tan = lambda s: np.array(tuple(w.tangent_at(s, position_mode=PositionMode.LENGTH)))  # noqa: E731
    ss = np.linspace(0.0, u_cl.length, 8001)
    k = int(np.argmax(np.array([pos(s) for s in ss]) @ g))
    sL = float(ss[k])
    e = u_cl.edges()
    nrm = np.cross(np.array(tuple(e[1].tangent_at(0.2))), np.array(tuple(e[1].tangent_at(0.8))))
    nrm /= np.linalg.norm(nrm)  # U の面の法線
    gin = g - (g @ nrm) * nrm
    gin /= np.linalg.norm(gin)
    sgn = 1.0 if np.cross(nrm, tan(sL)) @ -gin > 0 else -1.0
    s0, s1 = e[0].length, e[0].length + e[1].length  # U の曲がり

    def pose(s):
        x = tan(s)
        y = sgn * np.cross(nrm, x)  # 曲がりの内側
        return Location(Plane(origin=Vector(*pos(s)), x_dir=Vector(*x), z_dir=Vector(*np.cross(x, y)))).inverse()

    def height(dx):
        return MA.base_height(w, u_wall, outer_d=lambda _: od, key_s=sL, pose=pose(sL), lever_tube_dx=dx, cork_t=CORK_T)[0]

    # 臼は一番低い所のまま、レバー管の位置(臼からの距離 dx)を詰めて、台の高さを吹込管の水抜きにそろえる
    # (2026-12-19 ユーザー指示: 「水抜きゴムの厚さを1mm増やして高さを稼ぐことと1(レバー管を臼に近づける)の方向性を試す」)
    lo, hi = 6.0, 20.0
    hl, hh = height(lo), height(hi)
    print(f"bb34 water key: base height {hl:.3f} at dx {lo:g}, {hh:.3f} at dx {hi:g} (target {target_h:.3f})")
    if not (hl - target_h) * (hh - target_h) <= 0:
        raise ValueError("the target base height is out of reach by moving the lever tube")
    for _ in range(40):
        m = 0.5 * (lo + hi)
        hm = height(m)
        lo, hi, hl = (m, hi, hm) if (hl - target_h) * (hm - target_h) > 0 else (lo, m, hl)
    dx = 0.5 * (lo + hi)
    yk = sgn * np.cross(nrm, tan(sL))
    print(f"bb34 water key: gravity {np.round(g, 4).tolist()}, lowest point {np.round(pos(sL), 3).tolist()} at {sL:.3f} along the U (bend {s0:.3f}..{s1:.3f}); "
          f"lever tube dx {dx:.3f} (mouthpipe {MA.LEVER_TUBE_DX:g}), base height {height(dx):.3f} (target {target_h:.3f}), "
          f"nipple direction {np.round(-yk, 4).tolist()} ({math.degrees(math.acos(max(-1.0, min(1.0, float(-yk @ g))))):.2f} deg from gravity)")
    return MA.assembly_on(w, u_wall, prefix="bb34_", outer_d=lambda _: od, key_s=sL, pose=pose(sL), lever_tube_dx=dx, cork_t=CORK_T)


def mouthpipe_water_key(wall, cl):
    """吹込管の水抜き: a103 と同じ作り・同じ決め方(芯線の平面を z = 0、入口の直線を +X から 10° にした姿勢で、太い端の側で接線が水平になる所)。"""
    import mouthpipe_assy as MA

    return MA.assembly_on(cl, wall, cork_t=CORK_T)


def lever_parts():
    """第 1〜3 のレバー支持台(板 33.5、桂の形で切る)・レバーホルダ・レバー 1〜3(腕は a103 の円弧と直線)・ベアリングと連絡棒・
    回転子(+2.5、ザグリ)・レバーの軸のナット 2 つ。a103 の第 1〜3 植込は 202611 と同じ位置なので、a103 の形をそのまま使う。"""
    from build123d import Location, Plane

    sys.path.insert(0, str(ROOT / "cad/lever_holder/ocp"))
    import lever_holder as LH

    out = {}
    vf = VL._cached("valve_ferrules", VL._b_valve_ferrules)
    out.update({k: v for k, v in vf.items() if k.startswith(("lever_base_", "lever_holder", "lever1", "lever2", "lever3"))})
    rv = VL._cached("rotors123", VL._b_rotors123, [VL.REVOLVER123_EXTRA, VL.REVOLVER123_CBORE])
    out.update({k: v for k, v in rv.items() if k.endswith("_revolver")})
    out.update(VL._cached("lever123_links", VL._b_lever123_links, [VL.LEVER_ARM, VL.LEVER_ON, VL.LEVER_BASE_BAR_L, VL.REVOLVER123_EXTRA]))
    W = sum(w for _, w in VL.LEVER_NUT)
    nut = VL.lever_nut()
    hloc = VL.levers123_holder_location()
    out["lever_nut_1"] = hloc * Location(Plane(origin=(-W, 0, LH.TOP_R), z_dir=(1, 0, 0))) * nut
    out["lever_nut_2"] = hloc * Location(Plane(origin=(LH.DEPTH, 0, LH.TOP_R), z_dir=(1, 0, 0))) * nut
    return out


def slide3_parts():
    """B♭ 第 3 抜差(中管 −10 とムダ管、差し込んだ姿 d = 0)、F・B♭ 第 3 の頭管の底の支柱、B♭ 第 3 の 2 つの桂の支柱。"""
    import valve3_f3_slide as F3
    from build123d import Pos, Wire

    FBR = VL._fbr()
    b3 = VL._cached("v3_bb_slide", VL._b_v3_bb_slide)
    out = {f"Bb3_{k}": v for k, v in b3.items()}
    bows = {"brace_f3_bow": F3.build()[0]["bow"], "brace_bb3_bow": b3["bow"]}
    for name, (_, mod) in FBR.BOW_SELF.items():
        w = FBR.bow_centerline(mod)
        dv = bows[name].bounding_box().center() - w.bounding_box().center()
        if dv.length > 1e-3:
            w = Wire((Pos(dv.X, dv.Y, dv.Z) * w).edges())
        out.update(dict(VL.bow_bottom_brace(name, w)))
    a, b, (kind, dist), *_ = FBR.BACK_TO_BACK_CYL["brace_bb3_ferrules"]
    sa, sb = out["Bb3_ferrule_L"], out["Bb3_ferrule_R"]
    y = float(sa.bounding_box().max.Y - dist)
    ps, info = FBR.back_to_back_cyl("brace_bb3_ferrules", sa, FBR.radius_of(a), sb, FBR.radius_of(b), y, True)
    out.update(dict(ps))
    print(f"brace_bb3_ferrules: plane y {y:.3f}, gap {info['gap']:.3f}")
    return out


def main(folder: Path) -> None:
    from build123d import export_brep, import_brep

    ld = lambda n: import_brep(str(folder / f"{n}.brep"))  # noqa: E731
    wire = lambda n: ld(n).wires()[0] if ld(n).wires() else ld(n)  # noqa: E731
    out = {}
    out.update(lever_parts())
    out.update(slide3_parts())
    mp_cl = wire("mouthpipe_centerline")
    mk = mouthpipe_water_key(ld("mouthpipe_wall"), mp_cl)
    out["mouthpipe_wall"] = mk.pop("wall")
    out.update(mk)
    prm = json.loads((folder / "params.json").read_text())
    import mouthpipe_assy as MA

    th, _ = MA.base_height(mp_cl, ld("mouthpipe_wall"), cork_t=CORK_T)
    bk = bb34_water_key(ld("bb34_U_wall"), wire("bb34_U_centerline"), gravity(mp_cl), prm["x_end"], prm["od"], th)
    out["bb34_U_wall"] = bk.pop("wall")
    out.update(bk)
    od = folder / "out"
    od.mkdir(exist_ok=True)
    for k, v in out.items():
        export_brep(v, str(od / f"{k}.brep"))
    (od / "names.json").write_text(json.dumps(list(out)))
    print(f"exported {len(out)} parts to {od}")


if __name__ == "__main__":
    main(Path(sys.argv[1]))
