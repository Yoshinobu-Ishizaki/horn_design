"""model_horner の付属部品(2026-12-21 ユーザー指示「ベルには補強板、吹込管には補強管、補強座、吹込桂。ベルと1番管の間に支柱。ベルスクリューも」)。
Dahlia(model202611)の部品の作り方を、horner のベルの置き方(body_layout.bell_matrix)と吹込管(mouthpipe.centerline)に当てる。
- ベルスクリュー: cad/bellscrew の bellscrew_thread.build(detail=False)(外形)を M で置く。
- ベルの補強板: bell_assy の bell_body_plate.build_plate(M, ベル)(ベル胴の頂点 A に笹葉形の板を wrap で貼る)。
- ベルと1番管の間の支柱: bell_assy の bell_stay_seat.build(M, 1番管, ベル, ベルスクリュー)(ベルスクリューの細い端の上の座と、座から 1番管への支柱)。
- 吹込管の補強管・吹込桂: mouthpipe_sleeve と同じ寸法(入口から芯線に沿って 100 の円錐管、厚み 0.4。桂は外径 11・長さ 12、V 溝の飾り線)。
- 吹込管の補強座: mouthpipe_plate と同じ作り(吹込管の外面に厚み 0.4 の半割りの板、吹込管平面の +Z の側、太い端を 20° で斜めに切る)。
  範囲は、入口の側の端が沿う区間の終わりから END_PAST_FOLLOW(Dahlia の 18 と同じ)、芯線の長さ PLATE_LEN(Dahlia と同じ)。
202611 のモジュールは、名前が horner のもの(mouthpipe など)とぶつかるので、作る間だけ import のパスに入れて、終わったら外す。
"""

import math
import sys
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
for _p in (HERE, ROOT / "cad/valves/ocp", ROOT / "cad/bell03/tools", ROOT / "cad/bell03/ocp", ROOT / "src"):
    if str(_p) not in sys.path:
        sys.path.insert(0, str(_p))
from shape_cache import part  # noqa: E402

import m202611  # noqa: E402  202611 のフォルダを import のパスの後ろに足したままにする(キャッシュの判定で引けるように)

m202611.install("cad/basic_parts/ocp")

PLATE_LEN = 137.359  # 補強座の芯線の長さ。Dahlia と同じ(model202611 の mouthpipe worklog #25: 芯線 219.725 → 357.083)。2026-12-21 ユーザー指示「吹込補強座が長すぎ。座の範囲に相当する吹込管の芯線長さを Dahlia に合わせる」(前は沿う区間の始まり −10 から、193.871)
END_PAST_FOLLOW = 18.0  # 補強座: 沿う区間の終わりから入口の側へ(Dahlia と同じ)
PLATE_START_DX = 30.0  # 補強座の始まり(−X 側の端、x −90.48)を +X 側へずらす量(x で)。2026-12-21 ユーザー指示「吹込管補強板が長過ぎる。
# 開始する位置を x 側に 30mm ずらす」(長さ PLATE_LEN の始まり → ワールドの x が +30 の芯線の点)
PLATE_END_DX = 30.0  # 補強座の補強管の側の端(x 35.01)も +X 側へ(x で)。2026-12-21 ユーザー指示「右側の開始位置が変わってない。もっと補強管に近づくはず」
# → 補強座ぜんたいが x で +30(端 x 65.0、補強管の始まり x 87.8 まで芯線で約 23)


def plate_start_s(s_from, dx):
    """補強座の端の芯線の長さ: 吹込管の芯線の s_from の点から、ワールドの x が +dx の点(memo_value で覚える。始まりにも終わりにも使う)。"""
    from functools import partial

    from shape_cache import memo_value

    return float(memo_value("horner_plate_start_s", [round(s_from, 9), dx], __file__, partial(_plate_start_s, s_from, dx)))


def _plate_start_s(s_from, dx):
    from scipy.optimize import brentq

    import horner_mouthpipe as HMP

    w = HMP.centerline()
    n = w.length
    x = lambda q: float(w.position_at(q / n).X)  # noqa: E731
    target = x(s_from) + dx
    return brentq(lambda q: x(q) - target, s_from, s_from + 3 * abs(dx) + 10, xtol=1e-9) if dx else s_from


def model202611(*extra):
    """202611 のモジュールを借りる(m202611.borrowed。借りたモジュールは残し、名前が horner と同じものだけ退ける)。"""
    import m202611

    return m202611.borrowed(*extra)


def _bell_inputs():
    import body_layout as BL

    d = dict(BL.bell_parts())
    return BL.bell_matrix(), d["bell03_bell_wall"], d["bell03_branch1_wall"]


def bellscrew(M):
    import bell_place as BP
    from shape_cache import cached

    with model202611():
        import bellscrew_thread as BT

        screw = cached("bellscrew_outer", [BT.Y_SPLIT, BT.ARC_R, BT.D_BOT, BT.D_TOP], ROOT / "cad/bellscrew/ocp/bellscrew_thread.py",
                       lambda: BT.build(detail=False)[0])
    return BP.apply(screw, M)


def _pts(e, n=101):
    return np.array([tuple(e.position_at(t)) for t in np.linspace(0, 1, n)])


def c1_c2_design_y(M, seat, bell, branch):
    """bell_stay_seat.c1_c2 と同じ形を作るが、C2 を取る範囲(上は C1 の上の端、下はベルスクリューの細い端の端面)を、ワールドの Y でなく
    ベルの設計の y(ベルの軸の向き)で取る。Dahlia はベルを 15° 回しているだけなのでワールドの Y でも取れたが、horner は 30° 回すので、
    ワールドの Y の範囲では 1番管とベル芯線の平面の交線が外れる(2026-12-21 ユーザー指摘「(-21.65, -161.67, 77.26) 周辺のベル平面との交線が取れるはず」)。
    C1 は座の外側の面(座の外向きの法線 n の側の、長さ 1 を超える交線)、C2 は C1 に最も近い線(点列の最近点で選ぶ)。"""
    import bell_place as BP
    import bellscrew_thread as BT
    from build123d import Box, Pos, Wire
    from mouthpipe_stay import bell_plane, section_edges

    import bell_stay_seat as BSS

    Mi = np.linalg.inv(np.asarray(M, float))
    o, nb = bell_plane(M)
    _, n, _, _, _, _, _, _ = BSS.seat_frame(M, bell)
    e1 = [e for f in seat.faces() for e in section_edges(f, o, nb) if e.length > 1]
    if not e1:
        raise ValueError("C1: no edge on the seat")
    c1 = max(e1, key=lambda e: float(np.array(tuple(e.center())) @ n))
    P1 = _pts(c1)
    yd = (P1 @ Mi[:3, :3].T + Mi[:3, 3])[:, 1]
    y0, y1 = float(yd.min()), float(yd.max())
    lo = max(BT.Y_SPLIT + BT.ABOVE, y0 - 100.0)
    big = 2000.0
    win = BP.apply(Pos(0, (lo + y1) / 2, 0) * Box(big, y1 - lo, big), M)
    cut = []
    for f in branch.faces():
        for e in section_edges(f, o, nb):
            r = e & win
            cut += [x for x in r.edges() if x.length > 1e-6] if r is not None else []
    if not cut:
        raise ValueError(f"C2: branch 1 does not meet the bell plane in design y {lo:.1f}..{y1:.1f}")
    groups = []
    for x in cut:
        ends = [np.array(tuple(v)) for v in (x.start_point(), x.end_point())]
        for g in groups:
            if any(np.linalg.norm(a - np.array(tuple(b))) < 1e-4 for a in ends for gg in g for b in (gg.start_point(), gg.end_point())):
                g.append(x)
                break
        else:
            groups.append([x])
    near = [min(float(np.linalg.norm(_pts(x)[:, None] - P1[None], axis=2).min()) for x in g) for g in groups]
    g = groups[int(np.argmin(near))]
    c2 = Wire(g) if len(g) > 1 else g[0]
    print(f"seat C1 (design y {y0:.3f}..{y1:.3f}), C2: branch 1 x bell plane in design y {lo:.1f}..{y1:.1f}, {len(groups)} lines, "
          f"len {c2.length:.3f}, ends {np.round(list(c2.start_point()), 3).tolist()} {np.round(list(c2.end_point()), 3).tolist()}")
    return c1, c2


def bell_parts_extra():
    """[(名前, 形)]: ベルスクリュー、ベルの補強板、支柱座と支柱。"""
    from shape_cache import cached, fingerprint

    M, bell, branch = _bell_inputs()
    screw = bellscrew(M)
    Mk = np.round(np.asarray(M, float), 9).tolist()
    with model202611():
        import bell_body_plate as BBP
        import bell_stay_seat as BSS

        plate = cached("horner_bell_body_plate", [Mk, fingerprint(bell)], ROOT / "cad/model202611/bell_assy/ocp/bell_body_plate.py",
                       lambda: BBP.build_plate(M, bell))
        key = [Mk] + [fingerprint(x) for x in (bell, screw, branch)]
        src = ROOT / "cad/model202611/bell_assy/ocp/bell_stay_seat.py"
        BSS.c1_c2 = c1_c2_design_y  # C2 の範囲を設計の y で取る
        try:
            seat = cached("horner_bell_stay_seat", key + ["c2 design y"], src, lambda: BSS.build(M, branch, bell, screw))
            out = [("bell_stay_seat", seat[0]), ("seat_stay", seat[4])]
        except ValueError as e:
            # 2026-12-21: horner の 1番管はベル芯線の平面の中で座の高さの範囲に来ないので、Dahlia の支柱の作り方(C2)が使えない。座だけ出す
            print(f"stay seat: stay not built ({e}); seat only")

            def seat_only():
                P, n, v, u, _, _, _, bface = BSS.seat_frame(M, bell)
                return BSS.build_seat(bface, P, n, v, u)

            out = [("bell_stay_seat", cached("horner_bell_stay_seat_only", key, src, seat_only))]
    return [("bellscrew", screw), ("bell_body_plate", plate)] + out + [branch1_ferrule(branch)]


def branch1_ferrule(branch):
    """1番管と 1番管補助管(への字の管)の継ぎ目の桂(2026-12-21 ユーザー指示「1番管とその補助管のつなぎ目にも桂」)。L8、幅の中央を継ぎ目に。
    1番管の端の外径が桂の内径 12.8 より太ければ、内径をその外径に広げる(model202611 の WIDE_BORE と同じ)。"""
    from build123d import Align, Cylinder, Location, Plane, Vector

    import valve_layout as VL

    sys.path.insert(0, str(ROOT / "cad/tubes/ocp"))
    import ferrule as FE

    (_, _, _, p3), d = VL.he_tube_path()
    p, t = np.array(p3), np.array(d)
    # 1番管の端の円は B スプラインなので、閉じた辺のうち外形の箱の中心が継ぎ目にあるものの周長から半径を出す
    rs = [e.length / (2 * np.pi) for e in branch.edges() if e.is_closed and np.linalg.norm(np.array(tuple(e.bounding_box().center())) - p) < 0.05]
    r = max(rs) if rs else FE.ID / 2
    L = VL.VALVE_FERRULE_L
    g = FE.ferrule(L)
    if r > FE.ID / 2 + 1e-6:
        g = g - Cylinder(r, L, align=(Align.CENTER, Align.CENTER, Align.MIN))
    print(f"branch 1 ferrule: joint {np.round(p, 3).tolist()}, branch 1 end OD {2 * r:.3f} ({len(rs)} circles), ferrule ID {max(2 * r, FE.ID):.3f}")
    return ("ferrule_branch1_he_tube", Location(Plane(origin=Vector(*(p - L / 2 * t)), z_dir=Vector(*t))) * g)


def mouthpipe_parts_extra():
    """[(名前, 形)]: 吹込管の補強管、吹込桂、補強座。"""
    from build123d import Axis, Compound, Keep, Location, Plane, Polyline, Vector, Wire, make_face, revolve, split
    from shape_cache import cached

    import horner_mouthpipe as HMP

    w = HMP.centerline()
    P = np.array([[v.X, v.Y, v.Z] for v in w.vertices()] + [[q.X, q.Y, q.Z] for q in (w.position_at(t) for t in np.linspace(0, 1, 41))])
    with model202611():
        import ferrule as FE
        import mouthpipe_plate as MPL
        import mouthpipe_sleeve as MS
        import mouthpipe_try as MT

        from claude_cad.vss import variable_pipe_law

        # 補強管と吹込桂(mouthpipe_sleeve.hook と同じ)
        if w.edges()[-1].length < MS.SLEEVE_L:
            raise ValueError(f"entry straight {w.edges()[-1].length:.3f} is shorter than the sleeve {MS.SLEEVE_L}")
        q, t = w.position_at(1.0), w.tangent_at(1.0)
        t = Vector(t.X, t.Y, t.Z).normalized()
        d0, d1, _, _ = MS.sleeve_dims()
        SL, SW = MS.SLEEVE_L, MS.SLEEVE_WALL
        sec = Polyline((d0 / 2, 0, 0), (d1 / 2, 0, SL), (d1 / 2 + SW, 0, SL), (d0 / 2 + SW, 0, 0), close=True)
        loc = Location(Plane(origin=Vector(q), z_dir=-t))
        sleeve = loc * revolve(make_face(sec), axis=Axis.Z)
        ro = lambda z: (d0 + (d1 - d0) * z / SL) / 2 + SW  # noqa: E731
        R, zb, bw, bh = MS.RCV_OD / 2, FE.BEAD_OFFSET, FE.BEAD_W / 2, FE.BEAD_H
        rsec = Polyline((ro(0), 0, 0), (R, 0, 0), (R, 0, zb - bw), (R - bh, 0, zb), (R, 0, zb + bw), (R, 0, MS.RCV_L), (ro(MS.RCV_L), 0, MS.RCV_L), close=True)
        rcv = loc * revolve(make_face(rsec), axis=Axis.Z)

        # 補強座(mouthpipe_plate.hook と同じ作り、範囲は horner の芯線の沿う区間から)
        L = [e.length for e in w.edges()]  # thick straight, join, follow, entry
        Ltot = w.length
        s1b = L[0] + L[1] + L[2] + END_PAST_FOLLOW
        s0 = plate_start_s(s1b - PLATE_LEN, PLATE_START_DX)
        s1 = plate_start_s(s1b, PLATE_END_DX)
        nrm = np.linalg.svd(P - P.mean(axis=0), full_matrices=False)[2][2]
        nrm = nrm if nrm[2] > 0 else -nrm
        org = P.mean(axis=0)
        segs = MPL.sub_edges(w, s0, s1)

        def build():
            walls = []
            for sa, e in segs:
                ss = np.linspace(0.0, e.length, MPL.N_SEC)
                od = MT.bore(Ltot - (sa + ss)) + 2 * MT.WALL_MP
                kw = {} if e.geom_type.name == "LINE" else {"binormal": tuple(float(x) for x in nrm)}
                inner, _ = variable_pipe_law(Wire([e]), ss, od, solid=True, **kw)
                outer, _ = variable_pipe_law(Wire([e]), ss, od + 2 * MPL.PLATE_T, solid=True, **kw)
                half = split(outer - inner, bisect_by=Plane(origin=Vector(*org), z_dir=Vector(*nrm)), keep=Keep.TOP)
                walls += list(half.solids())
            plate = Compound(walls)
            q0v, t0v = w.position_at(s0 / Ltot), w.tangent_at(s0 / Ltot)
            t0 = np.array([t0v.X, t0v.Y, t0v.Z]) / t0v.length
            t0 = t0 - (t0 @ nrm) * nrm
            t0 /= np.linalg.norm(t0)
            ri0 = float(MT.bore(Ltot - s0)) / 2 + MT.WALL_MP
            A = np.array([q0v.X, q0v.Y, q0v.Z]) + ri0 * nrm
            th = np.deg2rad(MPL.BEVEL_DEG)
            pn = np.cross(np.cross(t0, nrm), np.cos(th) * t0 - np.sin(th) * nrm)
            if pn @ (30.0 * t0) < 0:
                pn = -pn
            cut = Plane(origin=Vector(*A), z_dir=Vector(*pn))
            return Compound([s for x in plate.solids() for s in split(x, bisect_by=cut, keep=Keep.TOP).solids()])

        key = [np.round(P, 9).tolist(), round(Ltot, 9), round(s0, 9), round(s1, 9), MPL.PLATE_T, MPL.BEVEL_DEG, MT.WALL_MP, MPL.N_SEC]
        plate = cached("horner_mouthpipe_plate", key, __file__, build)
    print(f"mouthpipe plate: centerline {s0:.3f} -> {s1:.3f} from the thick end (follow {L[0] + L[1]:.3f} .. {L[0] + L[1] + L[2]:.3f}); "
          f"sleeve {SL:g} on the entry straight {L[3]:.3f}")
    return [("mouthpipe_sleeve", sleeve), ("mouthpipe_receiver_ferrule", rcv), ("mouthpipe_plate", plate)]


FINGER_U_DAHLIA = 0.5511  # Dahlia の指掛けの、平面 x = −70 とベル芯線の交点の芯線のパラメータ


def finger_hook():
    """[(名前, 形)]: 小指掛け(2026-12-21 ユーザー指示「小指掛けも作成」)。cad/basic_parts/ocp/finger_hook_on_assy.hook をそのまま
    (a103 の _b_finger_hook と同じ: 位置は平面 x = LINE_X とベル芯線の交点から決まり、台座はベルの外面に wrap、台は台座で切る)。"""
    from shape_cache import cached

    M, bell, _ = _bell_inputs()

    def build():
        with model202611("cad/basic_parts/ocp"):
            import finger_hook_on_assy as FHA

            # horner はベルを 30° 回すので、平面 x = LINE_X とベル芯線が 2 か所(u 0.175 と 0.591)で交わる。Dahlia の交点(u 0.551、1 か所)に
            # 近い方を使う(2026-12-21)
            orig = FHA.bell_point
            FHA.bell_point = lambda M_, xh: [min(orig(M_, xh), key=lambda r: abs(r[0] - FINGER_U_DAHLIA))]
            _, shapes, names, _ = FHA.hook(M, None, [("bell03_bell_wall", bell)], plate=False)
        return dict(zip(names, shapes))

    return list(cached("horner_finger_hook", [np.round(np.asarray(M, float), 9).tolist()], ROOT / "cad/basic_parts/ocp/finger_hook_on_assy.py", build).items())


# 吹込管の支柱のベル側の線を切る y(ワールド)。Dahlia は y ≥ −10(ワールド)で切る。ベルの回転(Dahlia 15°、horner 30°)に合わせ、Dahlia の切る点
# (155.044, −10.012, 55.837)をベルの設計の座標 (316.236, 270.962, 0) に戻して horner の置き方で移した点 (142.073, 52.014, 53.392) の y
# (2026-12-21 ユーザー指示「ベルにつく範囲をベルの回転に合わせて相対的に変更。もっと Y を上げる。全体として V 字型に、吹込管につく部分とベルにつく部分の長さがほぼ均等に」)
STAY_BELL_Y_MIN = 52.014


def mouthpipe_stay(mp):
    """[(名前, 形)]: 吹込管(補強管)とベルの間の支柱(2026-12-21 ユーザー指示「吹込管とベルの間の支柱も作成」)。
    model202611 の mouthpipe_stay.build(M, 部品, ベル)をそのまま。mp: mouthpipe_parts_extra() と吹込管(mouthpipe.parts())の (名前, 形)。"""
    from shape_cache import cached, fingerprint

    M, bell, _ = _bell_inputs()
    d = dict(mp)
    with model202611():
        import mouthpipe_stay as MPS

        MPS.BELL_Y_MIN = STAY_BELL_Y_MIN
        key = [STAY_BELL_Y_MIN] + [np.round(np.asarray(M, float), 9).tolist()] + [fingerprint(x) for x in [bell] + [d[k] for k in MPS.STAY_INPUTS]]
        stay, _ = cached("horner_mouthpipe_stay", key, ROOT / "cad/model202611/body_assy/mouthpipe/ocp/mouthpipe_stay.py", lambda: MPS.build(M, d, bell))
    return [("mouthpipe_stay", stay)]


BRANCH1_BRACE_Y = -10.0  # 1番管とベルの支柱の平面(ワールドの y)。1番管が Z を下げ始める所(y = 0、body_layout.DROP_START_Y)の少し手前で、
# 1番管とベルの芯線が同じ平面にある範囲(2026-12-21 ユーザー指示「1番管の y = 0 近辺とベルの間にも支柱。1番管の Z が下がる少し前の、両者の芯線が同一平面の範囲」)


def _branch1_brace_point():
    """(C, T, L, 下げ始めの L): 1番管の平面の芯線の −X 側を上る所で、ワールドの y = BRANCH1_BRACE_Y になる点と接線。
    芯線の点を 3 万点取るので(24 秒)、memo_value で覚える(2026-12-21。前はキャッシュの判定の前に毎回計算していた)。"""
    import body_layout as BL

    M = BL.bell_matrix()
    w, _ = BL.branch1_wire_planar()
    n = w.length
    la = BL.drop_start_l()
    ls = np.linspace(la - 300.0, la, 30001)
    P = np.array([M[:3, :3] @ np.array(tuple(w.position_at(x / n))) + M[:3, 3] for x in ls])
    j = int(np.where(P[:, 1] >= BRANCH1_BRACE_Y)[0][0])
    lc = float(np.interp(BRANCH1_BRACE_Y, P[j - 1:j + 1, 1], ls[j - 1:j + 1]))
    C = M[:3, :3] @ np.array(tuple(w.position_at(lc / n))) + M[:3, 3]
    T = M[:3, :3] @ np.array(tuple(w.tangent_at(lc / n)))
    return C, T / np.linalg.norm(T), lc, la


def branch1_bell_brace():
    """[(名前, 形)]: 1番管とベルの間の支柱(座 2 枚と芯)。model202611 の f_slide_braces.tube_bell_brace と同じ作り
    (1番管の芯線の点 C とベルの外面の最近点 Q を結ぶ線を芯の軸に。1番管の側は局所の円筒に座、ベルの側は wrap の座)。
    C は、1番管の平面の芯線の −X 側を上る所で、ワールドの y = BRANCH1_BRACE_Y になる点(下げ始めより手前なので Z を下げる前と同じ)。"""
    from build123d import Line, Vector, Wire
    from shape_cache import cached, fingerprint, memo_value

    M, bell, branch = _bell_inputs()
    C, T, lc, la = (np.asarray(v) if i < 2 else float(v) for i, v in enumerate(memo_value("horner_branch1_brace_point", [BRANCH1_BRACE_Y], __file__, _branch1_brace_point)))

    def build():
        with model202611():
            import f_slide_braces as FSB

            r = FSB.local_outer_r(branch, C, T)
            cl = Wire([Line(Vector(*(C - 0.5 * T)), Vector(*(C + 0.5 * T)))])
            out, info = FSB.tube_bell_brace("brace_branch1_bell", cl, r, bell, edges="all")
            print(f"branch 1 - bell brace: C {np.round(C, 3).tolist()} (L {lc:.3f}, drop start {la:.3f}), branch 1 OD {2 * r:.3f}")
        return dict(out)

    key = [np.round(C, 6).tolist(), np.round(T, 6).tolist(), fingerprint(bell), fingerprint(branch)]
    return list(cached("horner_branch1_bell_brace", key, ROOT / "cad/model202611/body_assy/f_slide/ocp/f_slide_braces.py", build).items())


MP_BRACE_X = 0.0  # 吹込管とベル補強板の背合わせ支柱の平面 x(ベル補強板の中央、2026-12-21 ユーザー指示「x = 0 近辺のベル補強板のちょうど中央部あたり」)
MP_BRACE_Y = 26.65  # 吹込管とベルの背合わせ支柱の平面 y: 吹込管とベルの間隔が最小(1.394、つなぎの終わりの近く)の所(2026-12-21 ユーザー指示
# 「近接距離が 1.4 になったらその位置に 2 つ目の支柱」。scratch mp_bell_gap2.py)


def mouthpipe_bell_braces(mp_cl, mp_wall, plate):
    """[(名前, 形)]: 吹込管とベルの間の背合わせ支柱 2 つ(座 2 枚を張り合わせる、芯なし。model202611 の f_slide_braces.back_to_back と同じ。
    座の厚さ = 間 / 2)。どちらもベルの外面との間(ベルの側の座は補強板で切る)。"""
    from shape_cache import cached, fingerprint

    M, bell, _ = _bell_inputs()

    def build():
        out = {}
        with model202611():
            import f_slide_braces as FSB

            for name, plane in (("brace_mp_x0", ("x", MP_BRACE_X)), ("brace_mp_bell", MP_BRACE_Y)):
                shapes, info = FSB.back_to_back(name, mp_cl, None, bell, plane, tube=mp_wall)
                shapes = dict(shapes)
                # x = 0 は間が 3.16 と広いが、座 0.7 × 2 と芯にすると芯が 1.76 で brace_core の最小 2.0 に足りないので、背合わせ(座 1.58 × 2)のまま
                # x = 0 では吹込管はベル補強板の幅の外(+Z 側の脇)を通る。ベルの側の座が補強板にかかる所は補強板で切る
                b = shapes[f"{name}_seat_b"] - plate
                shapes[f"{name}_seat_b"] = b.solids()[0] if len(b.solids()) == 1 else b
                print(f"{name}: C {np.round(info['C'], 3).tolist()}, Q {np.round(info['Q'], 3).tolist()}, gap {info['gap']:.3f}, seats {info['t']:.3f} each, "
                      f"tube OD {2 * info['tube_r']:.3f}")
                out.update(shapes)
        return out

    key = [MP_BRACE_X, MP_BRACE_Y] + [fingerprint(x) for x in (mp_cl, mp_wall, plate, bell)]
    return list(cached("horner_mouthpipe_bell_braces", key, ROOT / "cad/model202611/body_assy/f_slide/ocp/f_slide_braces.py", build).items())


def f2_branch1_brace():
    """[(名前, 形)]: F 管 2(C 字)と 1番管の間の支柱(座 0.7 × 2 と芯。2026-12-21 ユーザー指示「F 管 2 と 1番管の最近接位置あたりにも支柱。
    支柱芯がそれぞれの表面に(ほぼ)直交するように位置や角度を選ぶ」)。2 本の芯線の最近接の 2 点 A(F 管 2)・B(1番管)を結ぶ線
    (両方の接線に直交 = 共通垂線)を芯の軸にするので、芯はどちらの管の表面にも直交する。作りは f_slide_braces.brace_between
    (それぞれの局所の円筒に座、芯 = 座の頂点の間)。1番管の半径はその場の断面から測る(テーパー)。"""
    from build123d import Bezier
    from scipy.optimize import minimize
    from shape_cache import cached, fingerprint

    import bell_place as BP
    import body_layout as BL
    import slides as SL
    import valve_layout as VL

    M, _, branch = _bell_inputs()

    def build():  # 芯線を作るところから中で(当たれば何もしない)
        p, d = (np.array(v) for v in VL.v3_f1_135_exit())
        s0 = p + VL.F2_V3_STRAIGHT * d
        e = np.array([VL.F_DETOUR_STRAIGHT_X[0], float(SL.f2_axes()[1][0][1]), VL.F_DETOUR_FERRULE_Z])
        de = np.array([1.0, 0.0, 0.0])
        a, b, p3, p4 = VL.F2_CURVE
        Q = [s0, s0 + a * d, s0 + 2 * a * d, np.array(p3), np.array(p4), e - 2 * b * de, e - b * de, e]
        c2 = Bezier(*[tuple(float(x) for x in q) for q in Q])
        c1 = BP.apply(BL.branch1_wire(), M)
        # 芯線どうしの最近接(点列で当たりを付けて、連続のパラメータで詰める)
        u = np.linspace(0, 1, 801)
        P2 = np.array([tuple(c2.position_at(x)) for x in u])
        P1 = np.array([tuple(c1.position_at(x)) for x in np.linspace(0, 1, 4001)])
        D = np.linalg.norm(P2[:, None] - P1[None], axis=2)
        i, j = np.unravel_index(np.argmin(D), D.shape)
        f = lambda v: float(np.linalg.norm(np.array(tuple(c2.position_at(v[0]))) - np.array(tuple(c1.position_at(v[1])))))  # noqa: E731
        r = minimize(f, [u[i], j / 4000], method="Nelder-Mead", options={"xatol": 1e-9, "fatol": 1e-9, "maxiter": 4000})
        A, B = (np.array(tuple(c.position_at(x))) for c, x in ((c2, r.x[0]), (c1, r.x[1])))
        ta, tb = (np.array(tuple(c.tangent_at(x))) for c, x in ((c2, r.x[0]), (c1, r.x[1])))
        ta, tb = ta / np.linalg.norm(ta), tb / np.linalg.norm(tb)
        uu = (B - A) / np.linalg.norm(B - A)
        with model202611():
            import f_slide_braces as FSB

            rb = FSB.local_outer_r(branch, B, tb)
            shapes, info = FSB.brace_between("brace_f2_branch1", A, ta, 6.4, B, tb, rb, FSB.T_SEAT, 0.0)
        ang = [float(np.degrees(np.arccos(abs(uu @ t)))) for t in (ta, tb)]
        print(f"F tube 2 - branch 1 brace: A {np.round(A, 3).tolist()} (F tube 2 C u {r.x[0]:.4f}), B {np.round(B, 3).tolist()} (branch 1 OD {2 * rb:.3f}), "
              f"centrelines {np.linalg.norm(B - A):.3f} apart, surface gap {np.linalg.norm(B - A) - 6.4 - rb:.3f}; core axis to the tangents {ang[0]:.3f} / {ang[1]:.3f} deg; "
              f"core {info['core_len']:.3f}")
        return dict(shapes)

    key = [VL.F2_CURVE, np.round(np.asarray(M, float), 9).tolist(), fingerprint(branch)]
    return list(cached("horner_f2_branch1_brace", key, ROOT / "cad/model202611/body_assy/f_slide/ocp/f_slide_braces.py", build).items())


# F 管抜差の外管 2 と 1番管の支柱の平面 x。最初はベル内円の中心の x(BELL_X 10)だったが、そこでは 1番管がまだ曲がっていて(接線の y 成分 −0.10)、
# 芯と 1番管の軸が 85.1° で座が傾いた → 芯が 1番管の軸に直交する x = 24.626(brentq)の近くの 24.6 へ(2026-12-21 ユーザー指示
# 「1番管側の座が斜めになっているので X 位置を + 側に移動して、座が傾かない位置に」)
F_BRACE_BRANCH1_X = 24.6


def f_slide_branch1_brace():
    """[(名前, 形)]: F 管抜差の外管 2 と 1番管の間の支柱(2026-12-21 ユーザー指示「F 管抜差外管 2 と 1番管にも支柱。例によって X 位置はベル内円中心に揃える」)。
    model202611 の f_brace_branch1 と同じ作りで、平面 x = F_BRACE_BRANCH1_X(芯が 1番管の軸に直交する所)の f_slide_braces.brace
    (それぞれの断面から局所の円筒を求め、外管の軸の点から 1番管の軸の点へ向かう線の上に、座 0.7 × 2 と芯)。外管の半径は 6.8。"""
    from shape_cache import cached, fingerprint

    import slides as SL

    _, _, branch = _bell_inputs()
    tube = dict(SL.outer_ferrules())["f_slide_outer_tube_2"]
    x = F_BRACE_BRANCH1_X

    def build():
        with model202611():
            import f_slide_braces as FSB

            shapes, info = FSB.brace("f_brace_branch1", tube, branch, x, ra=6.8)
        print(f"F slide outer 2 - branch 1 brace at x {x:g}: A {np.round(info['A'], 3).tolist()}, B {np.round(info['B'], 3).tolist()}, branch 1 OD {2 * info['rb']:.3f}, "
              f"core {info['core_len']:.3f}")
        return dict(shapes)

    return list(cached("horner_f_slide_branch1_brace", [x, fingerprint(tube), fingerprint(branch)], ROOT / "cad/model202611/body_assy/f_slide/ocp/f_slide_braces.py", build).items())


def _f4_brace_point():
    """(C, T): F 管 4 の芯線がワールドの y = BRANCH1_BRACE_Y を通る点と接線(芯線の点 8000 点。memo_value で覚える)。"""
    import tubes as TB

    w = TB.f4_centerline()
    u = np.linspace(0, 1, 8001)
    P = np.array([tuple(w.position_at(x)) for x in u])
    k = np.where(np.diff(np.sign(P[:, 1] - BRANCH1_BRACE_Y)))[0]
    if len(k) != 1:
        raise ValueError(f"F tube 4 crosses y {BRANCH1_BRACE_Y} {len(k)} times")
    j = int(k[0])
    uc = float(np.interp(BRANCH1_BRACE_Y, sorted(P[j:j + 2, 1]), u[j:j + 2] if P[j, 1] < P[j + 1, 1] else u[j:j + 2][::-1]))
    C, T = np.array(tuple(w.position_at(uc))), np.array(tuple(w.tangent_at(uc)))
    return C, T / np.linalg.norm(T)


def f4_bell_brace():
    """[(名前, 形)]: F 管 4 とベルの間の支柱(2026-12-21 ユーザー指示「F 管 4 とベルの間に支柱。Y 高さを 1番管とベルの間に入れたのとおよそ合わせる」)。
    F 管 4 の芯線がワールドの y = BRANCH1_BRACE_Y(−10)を通る点 C(ベルに沿う区間)で、1番管とベルの支柱と同じ作り(ただし間が狭いので
    f_slide_braces.back_to_back の背合わせ支柱: C とベルの外面の最近点の間に、座 = 間 / 2 を 2 枚)。"""
    from shape_cache import cached, fingerprint, memo_value

    import tubes as TB

    _, bell, _ = _bell_inputs()
    C, T = (np.asarray(v) for v in memo_value("horner_f4_brace_point", [BRANCH1_BRACE_Y], __file__, _f4_brace_point))

    def build():
        with model202611():
            import f_slide_braces as FSB

            # 間が狭く(座 0.7 × 2 と芯では芯が brace_core の最小 2.0 に足りない)、背合わせ(座 = 間 / 2)にする
            out, info = FSB.back_to_back("brace_f4_bell", TB.f4_centerline(), 6.4, bell, BRANCH1_BRACE_Y)
        print(f"F tube 4 - bell brace (back to back): C {np.round(info['C'], 3).tolist()}, Q {np.round(info['Q'], 3).tolist()}, gap {info['gap']:.3f}, seats {info['t']:.3f} each")
        return dict(out)

    return list(cached("horner_f4_bell_brace", [np.round(C, 6).tolist(), np.round(T, 6).tolist(), fingerprint(bell)], ROOT / "cad/model202611/body_assy/f_slide/ocp/f_slide_braces.py", build).items())


F_BRACE_MOUTHPIPE_X = 10.0  # F 管抜差の外管 1 と吹込管の支柱の平面 x(2026-12-21 ユーザー指示「F 抜差外管 1 と吹込管の間に支柱。x = 10 の位置」)


def _build_f_slide_mouthpipe_brace(tube, mp_wall, x):
    with model202611():
        import f_slide_braces as FSB

        shapes, info = FSB.brace("f_brace_mouthpipe", tube, mp_wall, x, ra=6.8)
    print(f"F slide outer 1 - mouthpipe brace at x {x:g}: A {np.round(info['A'], 3).tolist()}, B {np.round(info['B'], 3).tolist()}, "
          f"mouthpipe OD {2 * info['rb']:.3f}, core {info['core_len']:.3f}")
    return dict(shapes)


def f_slide_mouthpipe_brace(mp_wall):
    """[(名前, 形)]: F 管抜差の外管 1 と吹込管の間の支柱。model202611 の f_brace_mouthpipe と同じ作り(f_slide_braces.brace: 平面 x の断面から
    局所の円筒を求め、外管の軸の点から吹込管の軸の点へ向かう線の上に、座 0.7 × 2 と芯)。外管の半径は 6.8。
    重い計算はすべて cached の中(当たれば外管・吹込管の指紋を取るだけ)。"""
    from functools import partial

    from shape_cache import cached, fingerprint

    import slides as SL

    tube = dict(SL.outer_ferrules())["f_slide_outer_tube_1"]
    x = F_BRACE_MOUTHPIPE_X
    return list(cached("horner_f_slide_mouthpipe_brace", [x, fingerprint(tube), fingerprint(mp_wall)], __file__,
                       partial(_build_f_slide_mouthpipe_brace, tube, mp_wall, x)).items())


def _build_ferrule_bb2l_brace(fer, outer):
    with model202611():
        import f_slide_braces as FSB
        from ferrule import OD as FOD
        from outer_tube import OD

        shapes, info = FSB.back_to_back_cyl("brace_f12_ferrule_bb2l", fer, FOD / 2, outer, OD / 2)
    print(f"F tube 1/2 ferrule - Bb 2 outer L brace (back to back): Pa {np.round(info['Pa'], 3).tolist()}, Pb {np.round(info['Pb'], 3).tolist()}, "
          f"gap {info['gap']:.3f}, seats {info['t']:.3f} each")
    return dict(shapes)


def ferrule_bb2l_brace():
    """[(名前, 形)]: F 管 1・2 の継ぎ目の桂(valve_layout の f_detour_ferrule_1、軸 X)と B♭ 第 2 抜差の左の外管(Bb2_outer_tube_L、軸 Y)の間の
    芯のない支柱(2026-12-21 ユーザー指示「F 管 1,2 を繋ぐ桂と Bb 第 2 抜差外管の左側との間に支柱(芯なし)」)。model202611 の brace_st_l34_bb1 と同じ:
    f_slide_braces.back_to_back_cyl で、2 本の軸の共通垂線の上に、間を 2 枚の座(間 / 2 ずつ)で埋める。"""
    from functools import partial

    from shape_cache import cached, fingerprint

    import valve_layout as VL

    fer = VL.f_detour_parts()["f_detour_ferrule_1"]
    outer = VL.valve_slide_outers()["Bb2_outer_tube_L"]
    return list(cached("horner_ferrule_bb2l_brace", [fingerprint(fer), fingerprint(outer)], __file__,
                       partial(_build_ferrule_bb2l_brace, fer, outer)).items())


MAIN_J_BRACE_X = 95.0  # 主管抜差の短い外管と J 字管の短い足の支柱の平面 x(2026-12-21 ユーザー指示「主管抜差の外管の短い方から J 字管の足の短い方へも支柱。x=95」)


def _build_main_outer_j_brace(outer, j, x):
    with model202611():
        import f_slide_braces as FSB
        from outer_tube import OD

        shapes, info = FSB.brace("brace_main_outer1_j", outer, j, x, ra=OD / 2)
    print(f"main slide outer 1 - J tube brace at x {x:g}: A {np.round(info['A'], 3).tolist()}, B {np.round(info['B'], 3).tolist()}, "
          f"J tube OD {2 * info['rb']:.3f}, core {info['core_len']:.3f}")
    return dict(shapes)


def main_outer_j_brace():
    """[(名前, 形)]: 主管抜差の短い外管(main_slide_outer_tube_1、軸 X)と J 字管の短い足(第 4 の 2 階から出る側。x = 95 で (y 26.9, z 51))の支柱。
    f_slide_braces.brace(平面 x の断面から局所の円筒を求め、外管の軸の点から J 字管の軸の点へ向かう線の上に、座 0.7 × 2 と芯)。
    J 字管の断面は外管の点に近い方を取るので、x = 95 では短い足になる(長い足 (y 10, z 34) より近い)。"""
    from functools import partial

    from shape_cache import cached, fingerprint

    import slides as SL
    import valve_layout as VL

    outer = dict(SL.outer_ferrules())["main_slide_outer_tube_1"]
    j = VL.j_tube()
    x = MAIN_J_BRACE_X
    return list(cached("horner_main_outer_j_brace", [x, fingerprint(outer), fingerprint(j)], __file__, partial(_build_main_outer_j_brace, outer, j, x)).items())


def _build_ferrule_bell_branch1(M):
    with model202611("cad/model202611/body_assy/branch2/ocp"):
        import ferrule_bell_branch1 as FB

        fs, info = FB.parts(M)
    print(f"ferrule bell - branch 1: ID {info['ids'][0]:.3f} -> {info['ids'][1]:.3f}, axis {np.degrees(info['th']):.3f} deg from the joint tangent, offset {info['d']:.4f}")
    return dict(fs)


def ferrule_bell_branch1():
    """[(名前, 形)]: ベルと 1番管の継ぎ目の桂(2026-12-21 ユーザー指示「ベルと 1番管を繋ぐ桂をつける」)。model202611 の ferrule_bell_branch1
    (L14、内径・外径とも管に合わせた直線テーパ、軸はベル平面の中。継ぎ目は bell03 のベルの芯線の終わり)を、horner のベルの置き方 M で置く
    (model_a103 と同じ)。継ぎ目の前後 15 の芯線は bell03 のまま(horner の 1番管が bell03 から離れるのはその先)。"""
    from functools import partial

    from shape_cache import cached

    M, _, _ = _bell_inputs()
    key = np.round(np.asarray(M, float), 9).tolist()
    return list(cached("horner_ferrule_bell_branch1", key, __file__, partial(_build_ferrule_bell_branch1, M)).items())


MP_BB1R_BRACE_X = 45.0  # 吹込管と B♭ 第 1 抜差の右の外管の支柱の平面 x(2026-12-21 ユーザー指示「吹込管から Bb 第 1 抜差外管右側にも支柱。x=45」)


def _build_mouthpipe_bb1r_brace(outer, mp_wall, x):
    with model202611():
        import f_slide_braces as FSB
        from outer_tube import OD

        shapes, info = FSB.brace_cross("brace_mouthpipe_bb1r", outer, OD / 2, mp_wall, x)
    print(f"mouthpipe - Bb 1 outer R brace at x {x:g}: A {np.round(info['A'], 3).tolist()}, B {np.round(info['B'], 3).tolist()}, "
          f"mouthpipe OD {2 * info['rb']:.3f}, core {info['core_len']:.3f}")
    return dict(shapes)


def mouthpipe_bb1r_brace(mp_wall):
    """[(名前, 形)]: B♭ 第 1 抜差の右の外管(Bb1_outer_tube_R、軸 Y)と吹込管の支柱。外管の軸が平面 x = 45 の中にあるので、model202611 の
    brace_bb3l_branch1 と同じ f_slide_braces.brace_cross: 吹込管の平面 x の断面の中心 B の真横の、外管の軸の上の点 A(A → B が外管の軸と直角)。"""
    from functools import partial

    from shape_cache import cached, fingerprint

    import valve_layout as VL

    outer = VL.valve_slide_outers()["Bb1_outer_tube_R"]
    x = MP_BB1R_BRACE_X
    return list(cached("horner_mouthpipe_bb1r_brace", [x, fingerprint(outer), fingerprint(mp_wall)], __file__,
                       partial(_build_mouthpipe_bb1r_brace, outer, mp_wall, x)).items())


# 第 4 レバーホルダ(2026-12-21 ユーザー指示「第 4 レバー用のホルダを設計。1番管補助管を繋ぐ桂の上に乗せる。U 字の円弧側を +Y に向ける」
# 「a103 と同じ距離感で桂の上に乗せる。但し +Z に立てる」): a103 の _b_lever4_holder(桂の下、上面 = 桂の下端 − 1、背面は桂の中央から開きの側へ −4、
# 掴み 8 × 8 を桂の外面で切る、内のり 13)を上下に返す: 下の足の下面 = 桂の上端 + LEVER4_HOLDER_LIFT、掴みはそこから下へ。開き(足の先の R4)は +Y。
LEVER4_HOLDER_GAP = 13.0  # コの字の内のり(18 → 13: 2026-12-23 ユーザー指示「1-3 レバー側に嵌めるナットが 4 ホルダーの高さのせいではめられないので 13 にする。−Z 側の張り出しを落とす」。
# 管の側の足はそのまま、−Z 側の足だけ上がる。溝の中央 z 14.6 → 17.1、鍵管も 13。それまでは Dahlia と同じ 18。2026-12-21 ユーザー指示「コの字の内幅が 13 しかない。18 にする」。最初は a103 の 13)
LEVER4_HOLDER_LIFT = 1.0  # 下の足の下面を乗せる管(前は桂)の上端から上げる量(a103 の「上面を桂の下端から 1 下げる」を上下に返したもの)
LEVER4_PIVOT_Y = 54.0  # ホルダの軸(= 鍵管の軸、足の先の R4 の中心)の y(2026-12-22 ユーザー指示「指板先端のストロークを小さくするために、4 ホルダーを Dahlia のように
# コの字を突き出すタイプにして、軸の Y 値をもっと + 側に」。値は 2026-12-23 に四節リンクで決めた: 指板の中央のストロークが Dahlia の 11.1 と同じくらいになる位置。
# それまでは管の軸から +11 の 37.941 で、ローター 90° のストロークが 2 倍以上)。背面は y 43
LEVER4_HOLDER_SIDE = -1  # ホルダを乗せる側: +1 は管の +Z 側(上)、−1 は −Z 側(下)。2026-12-22 ユーザー指示「第 4 レバーホルダも Z の方向を逆にして。今ついている直管の −Z 側に乗せる」
# (第 4 植込のケース・回転子を Z で反転したのに合わせる。コの字は Z に対称なので向きはそのまま、位置だけ管の下へ)。それまでは +1
LEVER4_HOLDER_X = 40.0  # ホルダの幅(奥行き 8)の中心の x(第 3 → 第 4 の直管の上。2026-12-21 ユーザー指示 0 →「x=35 でした」→ 2026-12-22「ホルダの X 位置を +10」で 45 →「4 ホルダの X 位置を −5」で 40)


def _lever4_c_grip(ri, bar=0.0):
    """管(半径 ri)を両側から掴む C(cad/lever_base と同じ形: 円の中心から見て C_ANGLE 160°、厚さ中央 C_T_MID 3・端 C_T_END 0.5、
    外形は偏心円。管軸の方向に幅 WIDTH 8、厚さの方向から見て半楕円で切る)。局所座標は lever_base と同じ(管軸 Z、幅 z 0〜8、C の中央は +Y)。
    bar > 0 なら、lever_base の板と同じ厚さ BAR_T の付け根(C の中 ri + 1 から C の頂点の外 bar まで)を、C と一緒に半楕円で切る。
    lever_base の値は桂(⌀13.6)用で、桂を掴むときは ri = 6.8(lever_base の C と同じ形になる)。"""
    from build123d import Align, Box, CenterArc, EllipticalCenterArc, Face, Line, Plane, Pos, Wire, extrude

    import lever_base as LB

    e, ro = LB.outer_circle(ri=ri)
    a = math.radians(LB.C_ANGLE / 2)
    rho = ri + LB.C_T_END
    pi_r, po_r = (ri * math.sin(a), ri * math.cos(a)), (rho * math.sin(a), rho * math.cos(a))
    pi_l, po_l = (-pi_r[0], pi_r[1]), (-po_r[0], po_r[1])
    deg_out = math.degrees(math.atan2(po_r[1] - e, po_r[0]))
    c = Face(Wire([
        CenterArc((0, 0), ri, 90 - LB.C_ANGLE / 2, LB.C_ANGLE),
        Line(pi_l, po_l),
        CenterArc((0, e), ro, 180 - deg_out, -(180 - 2 * deg_out)),
        Line(po_r, pi_r),
    ]))
    body = extrude(c, LB.WIDTH, dir=(0, 0, 1))
    # 厚さの方向(X)から見た半楕円(lever_base.ellipse_side と同じ。上は C の頂点より外まで長方形)
    b, top, v_tip = LB.WIDTH / 2, ri + LB.C_T_MID, ri * math.cos(a)
    hi = top + 5.0
    w = Wire([
        Line((b, hi), (-b, hi)), Line((-b, hi), (-b, top)),
        EllipticalCenterArc((0, top), b, top - v_tip, 180, arc_size=180),
        Line((b, top), (b, hi)),
    ])
    side = Plane(origin=(0, 0, b), x_dir=(0, 0, -1), z_dir=(1, 0, 0)).location * Face(w)
    if bar > 0:
        body = body + Pos(0, ri + 1.0, 0) * Box(LB.BAR_T, LB.C_T_MID - 1.0 + bar, LB.WIDTH, align=(Align.CENTER, Align.MIN, Align.MIN))
    out = body & extrude(side, 2 * ri + 4, both=True)
    return out.solids()[0] if len(out.solids()) == 1 else out


def lever4_holder_axis():
    """第 4 レバーホルダの軸(足の先の R4 の中心を通る鉛直の線)の (x, y) と溝の中央の z(lever4_holder と同じ計算。2026-12-22)。"""
    import valve_layout as VL

    sys.path.insert(0, str(ROOT / "cad/lever_holder/ocp"))
    import lever4_holder as L4H
    from knuckle import OD

    z_tube = VL.c_knuckle_exit(-VL.PITCH, 0.0, 34.0)[2]
    sg = LEVER4_HOLDER_SIDE
    zc = z_tube + sg * (OD / 2 + LEVER4_HOLDER_LIFT + L4H.T + LEVER4_HOLDER_GAP / 2)
    return LEVER4_HOLDER_X, LEVER4_PIVOT_Y, zc


@part("horner_lever4_holder")
def lever4_holder():
    """[(名前, 形)]: 第 4 レバーホルダ(コの字は cad/lever_holder の lever4_holder、内のり LEVER4_HOLDER_GAP)と、乗せる管を掴む部分を一体に。
    掴む相手: 第 3 → 第 4 の直管と第 4 の枝管の継ぎ目の桂 ferrule_v4_straight(外径 13.6。valve_layout.valve_ferrules で −X 側の端をホルダの −X 側の面まで伸ばす。
    2026-12-23 ユーザー指示「4 ホルダは直管ではなく、伸ばした桂を掴む」。前は直管 ⌀12.8 を直に掴んでいた)。
    コの字は桂の −Z 側(LEVER4_HOLDER_SIDE)で +Y へ突き出す(軸の y は LEVER4_PIVOT_Y)。
    板と掴み(同日ユーザー指示「edge25 から +Z 側に斜めにおろして、直管は斜めの角度から両側を掴むようにして、支持台と同じように厚さ 3mm の板が掴む部分に対称に
    分かれるように」「ホルダの板部分は X から見たら常に厚さ 3mm」): 背面と管の側の足の内面の高さの角 Q(edge25)を下の面が通り、板の中心線が桂の中心を通る、
    厚さ 3・幅 8 の斜めの板。先は lever_base と同じ C(_lever4_c_grip)で、C の中央を板の向きにそろえるので、板は C に対称に分かれる。足の外面とは角で折れてつながる
    (どちらの板も厚さ 3)。桂の飾り線の所は、支持台と同じく桂の形で引く。"""
    from build123d import Face, Location, Plane, Polyline, Vector, Wire, extrude

    import valve_layout as VL

    sys.path.insert(0, str(ROOT / "cad/lever_holder/ocp"))
    sys.path.insert(0, str(ROOT / "cad/lever_base/ocp"))
    sys.path.insert(0, str(ROOT / "cad/tubes/ocp"))
    import ferrule as FE
    import lever4_holder as L4H
    import lever_base as LB
    from knuckle import OD

    a = np.array(VL.c_knuckle_exit(-VL.PITCH, 0.0, 34.0), float)  # 直管の始まり(第 3 の C 字の出口)。軸は +X
    c, r = np.array([LEVER4_HOLDER_X, a[1], a[2]]), OD / 2
    sg = LEVER4_HOLDER_SIDE
    z_bot = c[2] + sg * (r + LEVER4_HOLDER_LIFT)  # 管の側の足の外面(上に乗せるときは下の足の下面、下に吊るときは上の足の上面)
    zc = z_bot + sg * (L4H.T + LEVER4_HOLDER_GAP / 2)  # 溝の中央
    o = np.array([c[0], LEVER4_PIVOT_Y - L4H.HEIGHT, zc])  # 単品の y = 0(背面)、奥行きの中央(幅の中心)を x = LEVER4_HOLDER_X に
    h = Location(Plane(origin=Vector(*o), x_dir=Vector(1, 0, 0), z_dir=Vector(0, 0, 1))) * L4H.lever4_holder(LEVER4_HOLDER_GAP)
    # 斜めの板(YZ 断面。(y, s)、s は桂の中心からホルダの側へ測った z): 中心線は桂の中心から角 th、下(ホルダの側)の面が角 Q を通る
    hw, t = L4H.DEPTH / 2, L4H.T
    q = np.array([o[1] - c[1], r + LEVER4_HOLDER_LIFT + t])  # 背面の y と、管の側の足の内面
    th = math.atan2(q[1], q[0]) - math.asin(t / 2 / float(np.linalg.norm(q)))
    d, n = np.array([math.cos(th), math.sin(th)]), np.array([math.sin(th), -math.cos(th)])  # 板の向き、板の上の面の側の法線
    root = FE.R + LB.C_T_MID  # 斜めの板は C の頂点から先(付け根は _lever4_c_grip の bar で C と一緒に切る)
    s_leg = q[1] - t  # 足の外面
    up = d * ((s_leg - t / 2 * n[1]) / d[1]) + t / 2 * n  # 板の上の面と足の外面の交点(折れの角)
    sec = [root * d - t / 2 * n, q, np.array([q[0] + t, q[1]]), np.array([q[0] + t, s_leg]), up, root * d + t / 2 * n]
    ps = [(float(c[0] - hw), float(c[1] + p[0]), float(c[2] + sg * p[1])) for p in sec]
    plate = extrude(Face(Wire(Polyline(*ps, close=True).edges())), 2 * hw, dir=(1, 0, 0))
    # C の局所: 管軸 Z → +X、C の中央 +Y → 板の向き、幅 z 0〜8 の中央を x = LEVER4_HOLDER_X に
    dw = Vector(0, float(d[0]), float(sg * d[1]))
    g = Location(Plane(origin=Vector(c[0] - LB.WIDTH / 2, c[1], c[2]), x_dir=dw.cross(Vector(1, 0, 0)), z_dir=Vector(1, 0, 0))) * _lever4_c_grip(FE.R, bar=1.0)
    fer = VL.valve_ferrules()["ferrule_v4_straight"]
    out = h + plate + g - fer
    out = out.solids()[0] if len(out.solids()) == 1 else out
    pv = o + np.array([0.0, L4H.HEIGHT, 0.0])
    print(f"lever 4 holder: grips the ferrule v4_straight (OD {2 * FE.R:g}) at {np.round(c, 3).tolist()} with the C ({LB.C_ANGLE:g} deg) centred on a plate "
          f"T{t:g} W{2 * hw:g} sloping {math.degrees(th):.2f} deg from Y; plate lower face through (y {o[1]:.3f}, z {c[2] + sg * q[1]:.3f}), bend at y {c[1] + up[0]:.3f}; "
          f"groove centre z {zc:.3f} (gap {LEVER4_HOLDER_GAP:g}), opening +Y, pivot (R{L4H.TOP_R:g} centre) ({pv[0]:.3f}, {pv[1]:.3f}); "
          f"{len(out.solids())} solid(s), valid {out.is_valid}, volume {out.volume:.1f}")
    return [("lever4_holder", out)]


# 第 4 レバーの芯線(2026-12-21 ユーザー指示「第 4 レバーを設計。まず芯線だけ。Dahlia と同じ位置に親指板が来るようその部分の芯線を描く。Z も Dahlia と同じ」
# 「第 1 レバーから見て Dahlia と同じ」): Dahlia の第 4 レバーの親指板の直線(cad/lever/ocp/lever4.centerline の最初の辺、z 40: 先端 (48.562, 62.635)
# → 円弧の側の端 (40.955, 46.321)、長さ 18。軸 (39.273, 34.0, 40) のとき)を、第 1〜3 レバーのホルダの Dahlia → horner の移動(+Y 24.5、y 28.8 → 53.3。
# 支持台の板 9 → 33.5)だけずらす。
LEVER4_LINE_DAHLIA = ((48.562, 62.635, 40.0), (40.955, 46.321, 40.0))
LEVER1_SHIFT_DAHLIA = (0.0, 24.5, 0.0)


def lever4_centerline():
    """[(名前, 芯線)]: 第 4 レバーの芯線(今は親指板の直線だけ。先端 → 円弧の側の端)。"""
    from build123d import Line, Wire

    a, b = (tuple(float(v + s) for v, s in zip(q, LEVER1_SHIFT_DAHLIA)) for q in LEVER4_LINE_DAHLIA)
    print(f"lever 4 centreline (thumb plate straight): {a} -> {b}")
    return [("lever4_centerline", Wire([Line(a, b)]))]


def parts():
    import horner_mouthpipe as HMP

    mp = mouthpipe_parts_extra()
    out = bell_parts_extra() + mp + finger_hook() + branch1_bell_brace() + f2_branch1_brace() + f_slide_branch1_brace() + f4_bell_brace()
    hp = dict(HMP.parts())
    plate = dict(out)["bell_body_plate"]
    out += mouthpipe_bell_braces(hp["mouthpipe_centerline"], hp["mouthpipe_wall"], plate)
    out += f_slide_mouthpipe_brace(hp["mouthpipe_wall"])
    out += ferrule_bb2l_brace()
    out += main_outer_j_brace()
    out += mouthpipe_bb1r_brace(hp["mouthpipe_wall"])
    out += ferrule_bell_branch1()
    out += lever4_holder()
    try:
        out += mouthpipe_stay(mp + HMP.parts())
    except Exception as e:  # まだ horner の置き方に合っていなければ、支柱だけ出さない
        print(f"mouthpipe stay: not built ({type(e).__name__}: {e})")
    return out
