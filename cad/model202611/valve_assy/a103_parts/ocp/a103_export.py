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
U_KEY_SHIFT = 0.0  # bb34 の U の臼: 一番低い所から曲がりの中央へ寄せる芯線の長さ(2026-12-19 ユーザー指示「Bb34の臼の位置をもう少し中央に寄せて見ては?」)
LEVER_BASE_BAR_L = 9.0  # 第 1〜3 のレバー支持台の板の長さ(cad/lever_base の 9 = model202611。a103 は 33.5)
LEVER_ARM_SHIFT = 10.0  # 第 1〜3 レバーの足の先の突き出し(cad/lever の lever2.ARM_SHIFT = 202611。a103 も 2026-12-20 に −5 → 10 でそろえた)
LEVER_TUBE_DX = 12.0  # 水抜きの臼(V)からレバー管(孔)まで(a103 は 20)。2 つの水抜きで共通(2026-12-19 ユーザー指示「臼から孔まで12にします。Uの臼位置は今のママかえない。」)
LEVER_LEN = 40.0  # 水抜きレバーの長さ(軸の円弧、a103 は 50)。幅 3 の腕の先だけを短くする(2026-12-19 ユーザー指示「水抜きレバーの長さを概ね40mmにする」「レバー長さは幅3mmのところで調整するのよ」)
CORK_T = 4.0  # 水抜きのゴム(コルク)の厚さ: a103 の 3 から +1、皿もその分下げる(2026-12-19 ユーザー指示「水抜きゴムの厚さを1mm増やして高さを稼ぐ」)


def gravity(mp_centerline):
    """重力の向き(2026-12-19 ユーザー指示「吹込み管のマウスピース側の直線がマウスピースに向かって20度で上がる向きにした時に真下(ベル側へ向かう)」):
    楽器の面(XY)の中の向き g で、入口の直線の向き t(マウスピースへ)について −t·g = sin 20°。2 つの解のうちベルの側(−Y 側)。"""
    t = np.array(tuple(mp_centerline.tangent_at(1.0)))
    # g = (cos a, sin a, 0): −(tx cos a + ty sin a) = s → R cos(a − φ) = −s
    s, R, phi = math.sin(math.radians(RISE_DEG)), math.hypot(t[0], t[1]), math.atan2(t[1], t[0])
    gs = [np.array([math.cos(phi + k * math.acos(-s / R)), math.sin(phi + k * math.acos(-s / R)), 0.0]) for k in (1, -1)]
    return min(gs, key=lambda g: g[1])


def bb34_water_key(u_wall, u_cl, g, x_end, od):
    """bb34 の U に、吹込管と同じ水抜きを付ける。
    位置: 一番低い所(重力 g の向きに一番進んだ芯線の点)。レバーは吹込管の水抜きと共通(レバー管の位置は臼から LEVER_TUBE_DX)、
    台の高さ(垂線 H)の違いは吹込管のゴムの厚さで合わせる(2026-12-19)。返り値: (台の高さ, 部品)。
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

    # 臼は一番低い所のまま。レバー(レバー管の位置 dx = a103 の LEVER_TUBE_DX)は吹込管の水抜きと共通、台の高さの違いはゴムの厚さで合わせる
    # (2026-12-19 ユーザー指示「B34と吹込み管で水抜きのレバーの孔位置が共通でないのでは?」「レバー共通、ゴムであわせる。」「臼から孔まで12」。
    # 共通の dx では、どの dx でも U の台が高い: dx 6 で +0.25、dx 20 で +2.44)。U のゴムは CORK_T、吹込管のゴムを厚くしてそろえる(main)
    dx = LEVER_TUBE_DX
    sk = sL - U_KEY_SHIFT  # 臼の位置: 一番低い所から曲がりの中央の側へ U_KEY_SHIFT
    yk = sgn * np.cross(nrm, tan(sk))
    h = MA.base_height(w, u_wall, outer_d=lambda _: od, key_s=sk, pose=pose(sk), lever_tube_dx=dx, cork_t=CORK_T)[0]
    print(f"bb34 water key: gravity {np.round(g, 4).tolist()}, lowest point {np.round(pos(sL), 3).tolist()} at {sL:.3f} along the U, key at {sk:.3f} (shift {U_KEY_SHIFT:g}) (bend {s0:.3f}..{s1:.3f}); "
          f"lever tube dx {dx:g}, cork {CORK_T:g}, base height {h:.3f}, "
          f"nipple direction {np.round(-yk, 4).tolist()} ({math.degrees(math.acos(max(-1.0, min(1.0, float(-yk @ g))))):.2f} deg from gravity)")
    return h, MA.assembly_on(w, u_wall, prefix="bb34_", outer_d=lambda _: od, key_s=sk, pose=pose(sk), lever_tube_dx=dx, cork_t=CORK_T, lever_len=LEVER_LEN)


def mouthpipe_water_key(wall, cl, cork_t=None):
    """吹込管の水抜き: a103 と同じ作り・同じ決め方(芯線の平面を z = 0、入口の直線を +X から 10° にした姿勢で、太い端の側で接線が水平になる所)。"""
    import mouthpipe_assy as MA

    return MA.assembly_on(cl, wall, cork_t=CORK_T if cork_t is None else cork_t, lever_len=LEVER_LEN, lever_tube_dx=LEVER_TUBE_DX)


def lever_parts():
    """第 1〜3 の(レバー支持台は 202611 のまま。その孔(板 LEVER_BASE_BAR_L = 9)に合わせて置く)レバーホルダ・レバー 1〜3(腕は a103 の円弧と直線)・ベアリングと連絡棒・
    回転子(+2.5、ザグリ)・レバーの軸のナット 2 つ。a103 の第 1〜3 植込は 202611 と同じ位置なので、a103 の形をそのまま使う。"""
    from build123d import Location, Plane

    sys.path.insert(0, str(ROOT / "cad/lever_holder/ocp"))
    import lever_holder as LH

    out = {}
    # レバー支持台の板の長さは 202611 の 9(a103 の 33.5 はベルが +Y へ 25 動いた分を伸ばしたもの。2026-12-20 ユーザー指示
    # 「おや、レバー支持台のY方向の長さがおかしくなっているよ。」)。a103 のキャッシュと分けるため、長さをキーに入れる
    VL.LEVER_BASE_BAR_L = LEVER_BASE_BAR_L
    # 支持台が 9 だとレバーの軸が a103 より 24.5 バルブ側なので、足の先(突起の軸の y)の突き出し ARM_SHIFT を 202611 の 10 に戻す(a103 も 2026-12-20 から 10)。
    # 連絡棒は 202611 と同じ位置(2026-12-20 ユーザー指示「連絡棒を 202611 と同じに」)
    # 足の側面の形(支え部・幅 5・中間の直線 10 など)は a103 と共通(VL.LEVER_ARM、2026-12-20)。先の円弧の半径は ARM_SHIFT で変わる
    VL.LEVER_ARM = {**VL.LEVER_ARM, "ARM_SHIFT": LEVER_ARM_SHIFT}
    vf = VL._cached("valve_ferrules_m611", VL._b_valve_ferrules, [LEVER_BASE_BAR_L, VL.LEVER_ARM])
    # レバー支持台そのものは差し替えない(202611 の部品のまま。2026-12-20 ユーザー指示「レバーベース(支持台)はa103とは共通ではありません。」)
    out.update({k: v for k, v in vf.items() if k.startswith(("lever_holder", "lever1", "lever2", "lever3"))})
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
    mp_wall = ld("mouthpipe_wall")
    import mouthpipe_assy as MA

    prm = json.loads((folder / "params.json").read_text())
    th, bk = bb34_water_key(ld("bb34_U_wall"), wire("bb34_U_centerline"), gravity(mp_cl), prm["x_end"], prm["od"])
    out["bb34_U_wall"] = bk.pop("wall")
    out.update(bk)
    # 吹込管のゴムの厚さ: 台の高さが U と等しくなる厚さ(レバー・台は共通)
    hm = lambda c: MA.base_height(mp_cl, mp_wall, cork_t=c, lever_tube_dx=LEVER_TUBE_DX)[0] - th  # noqa: E731
    lo, hi = CORK_T, CORK_T + 6.0
    fl, fh = hm(lo), hm(hi)
    if fl * fh > 0:
        raise ValueError(f"no mouthpipe cork thickness in {lo:g}..{hi:g} gives the base height {th:.3f}")
    for _ in range(40):
        m = 0.5 * (lo + hi)
        fm = hm(m)
        lo, hi, fl = (m, hi, fm) if fl * fm > 0 else (lo, m, fl)
    ck = round(0.5 * (lo + hi), 2)
    print(f"mouthpipe water key: cork {ck:g} (bb34 U {CORK_T:g}) for the common base height {th:.3f} (mouthpipe {hm(ck) + th:.3f})")
    mk = mouthpipe_water_key(mp_wall, mp_cl, ck)
    out["mouthpipe_wall"] = mk.pop("wall")
    out.update(mk)
    od = folder / "out"
    od.mkdir(exist_ok=True)
    for k, v in out.items():
        export_brep(v, str(od / f"{k}.brep"))
    (od / "names.json").write_text(json.dumps(list(out)))
    print(f"exported {len(out)} parts to {od}")


if __name__ == "__main__":
    main(Path(sys.argv[1]))
