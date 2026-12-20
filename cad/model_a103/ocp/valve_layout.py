"""model_a103 の植込の並び: 第 1〜3(model202611 と同じ植込のユニット、cad/valves)と、第 4(valve4.py の 1 階層・6 本のバルブ)。

ワールドの座標は model202611 の植込組立(cad/valves/ocp/valve_row.py)と同じ: 第 3 / 第 2 / 第 1 が x = -35 / 0 / +35、軸は Z、
ケースの開口(蓋)の側が Z = 0 の面、枝管の階は F 管が Z 17・B♭ 管が Z 34。抜差は -Y 側へ伸びる。

第 4 の置き方(2026-12-13、Woodhead Horns の写真で蓋の側から見た並びを、植込の間隔 = 35 として読んだ):
- 位置: 第 1 の先(+X)へ V4_ALONG = 30(間隔の約 0.85 倍)、抜差と反対の側(+Y)へ V4_SIDE = 35(約 1.0 倍)。
- 蓋は第 1〜3 と反対の側(+Z、第 1〜3 のフランジ・レバーの側)。103 は第 4 の Z の向きが第 1〜3 と逆(2026-12-13 ユーザー指示。
  レバー側から撮った写真に第 4 の大きな円板が写っているのと合う)。valve4 の座標の +Z がそのままワールドの +Z。
- 口の平面は Z = V4_Z = 42.5(第 1〜3 の B♭ 管の階 Z 34 より上、階の間隔 17 の半分だけ上。試し。2026-12-13 ユーザー指示)。
  (一時、蓋を -Z に向けて口の平面を Z 14、そのあと F 管と B♭ 管の階の真ん中 Z 25.5 にしていた)
- 向き: valve4 の座標を Z 軸まわりに V4_ROT 回す。valve4 の角度 θ の口は、ワールドで V4_ROT + θ。
  口の 1 組が X 軸を向き、B♭ 入口が -X(第 3 の B♭ 側へ)を向く(ユーザー指示)。

    uv run python cad/model_a103/ocp/valve_layout.py
"""

from __future__ import annotations

import math
import re
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
sys.path.insert(0, str(HERE))
sys.path.insert(0, str(ROOT / "cad/valves/ocp"))
sys.path.insert(0, str(ROOT / "cad/bell03/tools"))
sys.path.insert(0, str(ROOT / "cad/bell03/ocp"))

import valve4 as V4  # noqa: E402

PITCH = 35.0
V1_X = PITCH
V4_ALONG, V4_SIDE = 30.0, 35.0  # 38 → 34(2026-12-14 ユーザー指示: −4 して全体をコンパクトに)→ 35(同日、+1)。それまで: 35 → 37 → 38(2026-12-13 ユーザー指示: 第 1 の 2 階の右の桂とのすき間が 0.2 程度になるよう 0.5 刻みで +Y へ。5 番の枝管だけのときは 37(0.124)、5 番にも桂 L8 を付けて桂どうしで 38(0.208。37.5 では 0.002 mm³ 重なる))
V4_X, V4_Y = V1_X + V4_ALONG, V4_SIDE
V4_Z = 47.0  # 口の平面のワールドの Z。46 → 46.5(2026-12-17 ユーザー指示「V4のZ位置を0.5上げます」)→ 47(同日「V4のZを更に+0.5」)。47 → 46(2026-12-16 ユーザー指示: ベルの基準高さと一緒に 1 下げる)。48 → 47(2026-12-14 ユーザー指示: 1 下げる)。それまで(25.5 → 42.5 → 47 → 48(2026-12-13 ユーザー指示: F 管 4 が B♭ 管 1 と 0.38 重なったので)、2026-12-13 ユーザー指示: X 方向から見て、6 番から X 方向に伸ばしたパイプと B♭ 管 3 の隙間が 0.2 になるよう 0.5 刻みで上げた。42.5 では −4.3、46.5 で −0.3、47 で 0.2。B♭ 管 1 とは 47 で −0.44、47.5 で 0.01、48 で 0.46)
TOWARD_V1 = math.degrees(math.atan2(0.0 - V4_Y, V1_X - V4_X))  # 第 4 から第 1 の軸へ向かう向き
# 口の 1 組(向かい合う 2 つ)が X 軸を向き、吹込管から入って B♭ 管へ抜ける口(B♭ 入口)が -X を向いて第 3 の B♭ 側に入る(2026-12-13 ユーザー指示)。
# → V4_ROT = 180 − 30 = 150。X 軸を向く組は B♭ 入口(180°)と B♭ 出口(0°)。
V4_ROT = 180.0 - V4.PORTS["bb_in"]
V4_REST_ROT = 0.0  # 第 4 ローターの静止の角度。0 = Open B♭、V4.ROT_F = Open F(2026-12-18 ユーザー指示で Open F を試し、12-19「第4はOpenBbにします」で 0)
V4_LINK_ARM = 0.0  # レバーとつなぐ回転子の腕: 足のある腕(切り欠きの円弧の向き)から回した角度。0 = 足のある腕、180 = もう 1 つの腕(Open F を試したとき、2026-12-18)。Open B♭ で 0(12-19)
V4_NOTCH_DIR_WORLD = -60.0  # 第 4 ローターのレバー側の軸のかまぼこ型の切り欠き: 円弧の向き(組立の +X から、B♭ の位置で。2026-12-18 ユーザー指示 −30、同日 −60 に変更)。回転子の足のある腕もこの向き


# 第 4 の口の番号(2026-12-13 ユーザー指示): +X を向く口が 1、そこから反時計回りに 2, 3, …, 6。
PORT_NO = {1: "bb_out", 2: "bell", 3: "f_out", 4: "bb_in", 5: "mouthpipe", 6: "f_in"}
# 曲がった枝管にする口: 番号 → (2 本目の水平の向き(ワールド、+X から反時計回り)、+Z 側へ上がるか)
#   5(吹込管から): 入口の軸が -Y を向き、+Z 側へ斜めに上がる(2026-12-13 ユーザー指示)
BENT = {5: (270.0, True)}
# 平面の中で曲げて +X へ向ける口: 番号 → (曲げ角、軸から角まで、端面の x(第 4 の中心から))(2026-12-13 ユーザー指示: 2・6 を 60° 曲げて +X、
# 端面の x は切りよく、桂が 4 被せられる)。角は 5 番と同じく曲げの内側の稜線がケースに当たる手前(重なりが出るのは 18.354、+0.016)。
# 端面の x: 16 / 16.5 / 17 では 4 被せた桂 L8 がケース(0.67 / 0.50 / 0.03 mm³)や曲がりに当たる → 18(2 本目の直線 8.815)
BENT_PLANAR = {2: (60.0, 18.37, 18.0), 6: (60.0, 18.37, 18.0)}
# 2 本目を +Z へ上げる角(度)。2026-12-17 ユーザー指示「V4の6番の枝管の出口のベクトルを(1,0,0)ではなく(cos(10),0,sin(10))となるようにする」:
# 曲げ角を acos(cos(上げ角)·cos(平面の曲げ角)) にし、曲げの面を 1 本目の軸まわりにねじる(bent_knuckle、5 番と同じ作り方)。端面の x はそのまま
BENT_PLANAR_UP = {}  # 同日ユーザー指示で取り消し(6 番の 10° は使わない)


def _planar_bend(no):
    """BENT_PLANAR の口 no の (曲げ角、角までの長さ、2 本目の長さ、上げ角(ラジアン)、口のワールドの角度(ラジアン))。"""
    bend_h, corner, ex = BENT_PLANAR[no]
    e = math.radians(BENT_PLANAR_UP.get(no, 0.0))
    a = math.radians(V4_ROT + V4.PORTS[PORT_NO[no]])
    bend = math.degrees(math.acos(math.cos(e) * math.cos(math.radians(bend_h))))
    l2 = (ex - corner * math.cos(a)) / math.cos(e)
    return bend, corner, l2, e, a
V4_FERRULES = {5: (8.0, 4.0)}  # 桂を付ける曲がった枝管: 番号 → (長さ、差し込み)(5 番に L8、2026-12-13 ユーザー指示)


def v4_transform():
    from build123d import Pos, Rot

    return Pos(V4_X, V4_Y, V4_Z) * Rot(0, 0, V4_ROT)


def port_world_angles() -> dict[str, float]:
    return {n: (V4_ROT + a) % 360.0 for n, a in V4.PORTS.items()}


# 左側(-X)の枝管を、F・B♭ のどちらの階も +Y へ曲げる植込(2026-12-13 ユーザー指示: 第 3 の左側の枝管は +Y 側に出る)。
# model202611 では -X へ曲がる。ユニットは反転して置く(x → -x)ので、ワールドの左側はケースの座標の 45° の枝管。
# 曲げる向きを逆(時計回り → 反時計回り)にすると、2 本目はケースの座標の +Y(反転しても +Y)を向く。
LEFT_TO_PLUS_Y = {"valve3"}


def left_knuckle_plus_y(x0: float, knuckle_name: str):
    from build123d import Pos, Rot

    import valve_row as VR
    from valve_assy import place_knuckle
    from valve_case import SPACING, Z_LOW

    lv = int(knuckle_name.split("_L")[1].split("_")[0])
    z = Z_LOW + (lv - 1) * SPACING
    return Pos(x0, 0, VR.Z_TOP) * Rot(0, 180, 0) * place_knuckle(45.0, +1, z)


# 桂(cad/tubes の ferrule、外径 13.6 / 内径 12.8)を付ける枝管: 植込 → [(枝管の名前、桂の長さ、管に差し込む長さ)]
#   第 1 の 2 階(B♭ 管の階、Z 34)の右(+X)へ出る枝管に L8(2026-12-13 ユーザー指示)。差し込みは 4(第 4 の口と同じ)
FERRULES = {"valve1": [("knuckle_L1_135", 8.0, 4.0)]}


def knuckle_end(x0: float, knuckle_name: str):
    """model202611 の枝管(valve_assy の KNUCKLE_LAYOUT のまま)の先の端の、ワールドの点と向き。"""
    import valve_row as VR
    from knuckle import D1, L2
    from valve_assy import KNUCKLE_LAYOUT
    from valve_case import SPACING, Z_LOW

    lv = int(knuckle_name.split("_L")[1].split("_")[0])
    ang = float(knuckle_name.rsplit("_", 1)[1])
    turn = dict(KNUCKLE_LAYOUT)[ang]
    z = Z_LOW + (lv - 1) * SPACING
    a2 = math.radians(ang + 45.0 * turn)
    cx, cy = D1 * math.cos(math.radians(ang)), D1 * math.sin(math.radians(ang))
    ex, ey = cx + L2 * math.cos(a2), cy + L2 * math.sin(a2)
    # ユニットの置き方(x → x0 − x、z → Z_TOP − z)
    return (x0 - ex, ey, VR.Z_TOP - z), (-math.cos(a2), math.sin(a2), 0.0)


def ferrule_on(x0: float, knuckle_name: str, length: float, insert: float):
    import sys as _s

    from build123d import Plane

    _s.path.insert(0, str(ROOT / "cad/tubes/ocp"))
    from ferrule import ferrule

    (ex, ey, ez), d = knuckle_end(x0, knuckle_name)
    return Plane(origin=(ex - insert * d[0], ey - insert * d[1], ez - insert * d[2]), z_dir=d) * ferrule(int(length))


BELL_X, BELL_B = 10.0, -35.0  # 曲げ内側の円(直径 275)の中心の X・Y(model202611 は 5・−60)。2026-12-16 ユーザー指示: Y −23 → −35。2026-12-13: −40(F 管 1 から 5)のあと、親指用の第 4 レバーの場所を空けるため、販売店の写真(レバー側から、Trevor Jones)で第 2 の円板に対するベルの曲げ内側の縁(左・上・右)の円の中心を読み、0.5 単位で決めた(植込の間隔と円の直径で縮尺 2.57〜2.82 px/mm → (+10, −22〜−24))
BRANCH1_END_DY = 9.567488  # 2026-12-16 ユーザー指示「1番管の水平Y値をさらに10上げましょう」: y −35 → −25 になる値。その前 2026-12-16 ユーザー指示「1番管の水平部を-35にします」: ワールドの y −41.041 → −35.000 になる値。 2026-12-16 ユーザー指示「1番管、F管3などの水平部への条件をまず撤回」: −15.509817(y −50)→ もとに戻す(y −41.041)。 2026-12-16 ユーザー指示「1番管の水平部は-50にしよう」: ワールドの y −41.041 → −50.000 になる値(3.476466 − 10 → −15.509817)。 1番管の末端の直線の高さ(円板の中心から、組立の姿勢で上へ。bell03 は 3.476466)。2026-12-13 ユーザー指示: 1番管の Y を 10 下げる
BRANCH1_END_S = 73.0  # 1番管の末端の位置(make_centerline の BRANCH_END_S と同じ意味。31.732023 → 73.0: 端面の x 41.732 → 83 = V4_X + 18、2026-12-13)
SHOW_BRANCH2 = True  # 2026-12-17「管を表示」。 2026-12-17「単純なU字で結ぶ」で芯線を表示。その前 "ends"。 2026-12-17 ユーザー指示「2番管は両端の直線を除いて一旦消す」("ends")。 2026-12-17 ユーザー指示「2番管の芯線だけをまず表示」。True で管、False で出さない。 2026-12-16 作り直したので表示に戻す。 2 番管を表示するか(2026-12-16 ユーザー指示「2番管とF管4のZ方向の上下関係を逆にします。そのため、まず一旦2番管を非表示に」)
BELL_DZ = 0.5  # 2026-12-16 ユーザー指示「ベルの植込に対する基準高さをやはり1mm下げる」1.5 → 0.5(Z 49.5 → 48.5)。 ベル - 1番管組立を植込に対して Z へ上げる量(曲げ内側の円の中心の Z = bell_place.BELL_C + BELL_DZ)。2026-12-13 ユーザー指示: X 方向から見て 1番管の延長が F 管 4 に当たらないように。0.5 刻みで 0 → −1.03、1 → −0.03、1.5 → 0.46
BRANCH1_ARC_R = 58.1  # 2026-12-17 ユーザー指示「1番管の全長を10mm短くするためにCカーブの曲率を下げる」: 49.5 → 58.1(1番管 531.455 → 521.467、−9.988。55: 525.545、60: 518.607)。 2026-12-16 ユーザー指示「1番管のC字部の曲率を上げます」(水平部 y −35 で、−X 側の太い側との近接距離 5 程度、芯線で測る): 60 → 49.5(9.94 → 5.11)。その前(水平部 y −50 のとき)38 で 5.00。 2026-12-16 ユーザー指示「1番管のC字に直線につながる部分の曲率を(上げて)、ベルに近づける。近接距離が5mm程度になるように(距離は芯線で測る)」: −X 側の太い側(ベルの芯線 L ≈ 207、⌀51)との距離(芯線の距離 − 外半径 2 つ)60 → 9.19、38 → 5.00(1番管 449.702 → 505.391)。それまで: 2026-12-16 ベルの Y −23 → −35 に合わせて 58 → 60。 1番管の渦巻きから末端の直線(+Y 側の水平線)へつなぐ円弧の半径(bell03 の BRANCH_ARC_R と同じ値から。2026-12-16 ユーザー指示: 大きくして 1番管を短くする)
BELL_ROT_Z = 5.0  # ベルの Z 軸まわりの回転(リム中心まわり、設計の座標から)。model202611 は 15°、2026-12-13 ユーザー指示で 5°


def bell_parts():
    """ベル - 1番管組立(bell03)を、model202611 と同じ所に置く(2026-12-13 ユーザー指示: まずは model202611 と同じ様に)。
    第 1〜3 植込の座標が model202611 と同じなので、変換もそのまま: bell_place.placed_manual(BELL_X, BELL_B, BELL_C) のあと、
    ベル芯線の +Y の最高点の接線まわりに TILT_DEG(cad/bellscrew/ocp/assy_with_valves.py の setup と同じ)。
    Z 軸まわりの回転は BELL_ROT_Z = 5°(model202611 は 15°。2026-12-13 ユーザー指示)。曲げ内側の円の中心 (5, −60, 48) は同じ。"""
    import bell_place as BP
    import numpy as np
    from shape_cache import cached


    info = cached("bell03_walls", BP.WALL, ROOT / "cad/bell03/ocp/bell03_surface.py", BP.build_bell)
    M = bell_matrix()  # placed_manual と同じ作り方で、Z 軸まわりの回転だけ BELL_ROT_Z(model202611 は 15°)
    branch = cached("a103_branch1_wall", [BELL_ROT_Z, BRANCH1_END_S, BRANCH1_END_DY, BRANCH1_ARC_R, BP.WALL], __file__, branch1_wall)
    out = [("bell03_bell_wall", BP.apply(info["bell"], M)), ("bell03_branch1_wall", BP.apply(branch, M))]
    if SHOW_BELL_PLATE:
        out.append(("bell_body_plate", _cached("bell_body_plate", lambda: _b_bell_plate(M, out[0][1]), [np.round(M, 9).tolist()])))
    if SHOW_BELLSCREW:
        out.append(("bellscrew", BP.apply(bellscrew_design(), M)))
    if SHOW_BELL_STAY_SEAT:
        out += list(_cached("bell_stay_seat", lambda: _b_bell_stay_seat(M, out[0][1], out[1][1]), [np.round(M, 9).tolist()]).items())
    if SHOW_FINGER_HOOK:
        out += list(_cached("finger_hook", lambda: _b_finger_hook(M, out[0][1]), [np.round(M, 9).tolist()]).items())
    return out


SHOW_FINGER_HOOK = True  # 指掛け(2026-12-17 ユーザー指示「指掛けも配置。これも植込に対する相対位置が202611と同じ」)


def _b_finger_hook(M, bell):
    """指掛け: cad/basic_parts/ocp/finger_hook_on_assy.hook をそのまま(位置は平面 x = LINE_X とベル芯線の交点から決まる。
    第 1〜3 植込の x が model202611 と同じなので、植込に対する x の位置も同じ)。台座はベルの外面に wrap、台は台座で切る。"""
    with _model202611_path():
        sys.path.insert(0, str(ROOT / "cad/basic_parts/ocp"))
        import finger_hook_on_assy as FHA

        _, shapes, names, _ = FHA.hook(M, None, [("bell03_bell_wall", bell)], plate=False)
    return dict(zip(names, shapes))


SHOW_BELL_PLATE = True  # 朝顔補強板(2026-12-17 ユーザー指示「朝顔補強板を配置。このモデル特有になります。そのX位置は植込との相対位置を202611と同じにする」)


def _b_bell_plate(M, bell):
    """朝顔補強板: model202611 の bell_assy/ocp/bell_body_plate.build_plate と同じ作り方(ベル外面 × ベル平面の交線で y が最大の点を頂点に、
    幅 24・両端の笹葉 24 のブランクを wrap で貼り、外側へ 0.4)を、a103 のベルの置き方 M で。板の直線の範囲は組立の x −50..50
    (X_LO・X_HI)のまま: 第 1〜3 植込の x が model202611 と同じなので、植込との相対位置も同じ。"""
    with _model202611_path():
        import bell_body_plate as BBP

        return BBP.build_plate(M, bell)


class _model202611_path:
    """model202611 の部品を借りる間だけ import のパスを足し、出るときに元に戻す(同じ名前のモジュール(mouthpipe など)を a103 のものから取り違えないように)。
    借りている間に読まれた、a103 と同じ名前のモジュールは捨てる。"""

    def __enter__(self):
        self.path, self.mods = list(sys.path), set(sys.modules)
        sys.path.insert(0, str(ROOT / "cad/model202611/bell_assy/ocp"))
        return self

    def __exit__(self, *exc):
        sys.path[:] = self.path
        for m in set(sys.modules) - self.mods:
            f = getattr(sys.modules[m], "__file__", None) or ""
            if "model202611" in f and (HERE / f"{m}.py").exists():
                del sys.modules[m]
        return False


SHOW_BELL_STAY_SEAT = True  # スクリューの近くの支柱と座(2026-12-17 ユーザー指示「ベル1番管のレベルで、スクリューの近くに配置される支柱と座を配置。座の位置はベル太端から見て202611と同じ位置」)


def _b_bell_stay_seat(M, bell, branch):
    """model202611 の bell_assy/ocp/bell_stay_seat.build と同じ作り方: 座の基準点はベルの設計の座標(ベルスクリューの細い端の端面 + 4 の平面)で決まるので、
    ベル(太端)から見た位置は model202611 と同じ。支柱は座から 1番管へ。"""
    with _model202611_path():
        import bell_stay_seat as BSS

        screw = BP_apply_screw(M)
        shapes = BSS.build(M, branch, bell, screw)
    return {"bell_stay_seat": shapes[0], "seat_stay": shapes[4]}


def BP_apply_screw(M):
    import bell_place as BP

    return BP.apply(bellscrew_design(), M)


SHOW_BELLSCREW = True  # ベルスクリュー(cad/bellscrew、組立用の外形だけ)をベルと同じ変換で置く(2026-12-17 ユーザー指示「ベルスクリューをつけてみて」)


def bellscrew_design():
    """ベルスクリューの外形(ベルの設計の座標)。cad/bellscrew/ocp/assy_with_valves.py の setup と同じキャッシュ。"""
    sys.path.insert(0, str(ROOT / "cad/bellscrew/ocp"))
    import bellscrew_thread as BT
    from shape_cache import cached

    return cached("bellscrew_outer", [BT.Y_SPLIT, BT.ARC_R, BT.D_BOT, BT.D_TOP], ROOT / "cad/bellscrew/ocp/bellscrew_thread.py",
                  lambda: BT.build(detail=False)[0])


def bell_matrix():
    """ベル - 1番管組立の、設計の座標 → ワールドの 4×4 行列(bell_parts と同じ)。"""
    import numpy as np

    import bell_place as BP
    from make_centerline import geometry

    a = math.radians(BELL_ROT_Z)
    c = geometry()["c"]
    cx, cy = c[0] * math.cos(a) - c[1] * math.sin(a), c[0] * math.sin(a) + c[1] * math.cos(a)
    M = np.array([[math.cos(a), -math.sin(a), 0, BELL_X - cx], [math.sin(a), math.cos(a), 0, BELL_B - cy], [0, 0, 1, BP.BELL_C + BELL_DZ], [0, 0, 0, 1]])
    if BP.TILT_DEG:
        M, _, _ = BP.tilt_about_top_tangent(M, BP.TILT_DEG)
    return M


def branch1_end():
    """1番管の細端の芯線の端面の中心(ワールド)と向き。"""
    import numpy as np

    M = bell_matrix()
    w = branch1_wire()
    e, t = np.array(list(w.position_at(1.0))), np.array(list(w.tangent_at(1.0)))
    return tuple(M[:3, :3] @ e + M[:3, 3]), tuple(M[:3, :3] @ t)


def v4_bent_knuckle_end(no: int):
    """第 4 の口 no の、ねじった枝管(BENT)の 2 本目の端面の中心(ワールド)と、外向きの軸。"""
    import numpy as np
    from build123d import Location, Rot, Vector
    from knuckle import L2

    toward, up = BENT[no]
    n = PORT_NO[no]
    a = V4.PORTS[n]
    delta = ((toward - V4_ROT) - a + 180.0) % 360.0 - 180.0
    turn = 1 if delta >= 0 else -1
    phi = math.degrees(math.acos(math.tan(math.radians(abs(delta))) / math.tan(math.radians(V4.KNUCKLE_BEND))))
    twist = (phi if up else -phi) * turn
    b = math.radians(V4.KNUCKLE_BEND)
    u2 = np.array([math.cos(b), turn * math.sin(b), 0.0])
    e = np.array([V4.KNUCKLE_CORNER, 0.0, 0.0]) + L2 * u2
    T = v4_transform() * Rot(0, 0, a) * Rot(twist, 0, 0)
    pe = (T * Location(Vector(*e))).position
    pd = (T * Location(Vector(*(e + u2)))).position - pe
    return (pe.X, pe.Y, pe.Z), (pd.X, pd.Y, pd.Z)


def v4_planar_knuckle_end(no: int):
    """第 4 の口 no の、平面の中で曲げた枝管(BENT_PLANAR)の端面の中心(ワールド)と向き(+X)。"""
    bend, corner, l2, e, a = _planar_bend(no)
    y = V4_Y + corner * math.sin(a)
    return (V4_X + BENT_PLANAR[no][2], y, V4_Z + l2 * math.sin(e)), (math.cos(e), 0.0, math.sin(e))


def branch1_wire():
    """1番管の芯線(設計の座標)。make_centerline.build_branch_wire と同じで、rot_z = BELL_ROT_Z、末端の直線の長さを BRANCH1_END_S にする
    (2026-12-13 ユーザー指示: 細端の芯線の端面の x を、第 4 の 2・6 番の枝管の端(V4_X + 18 = 83)にそろえる。bell03 は 31.732023)。"""
    import numpy as np
    from build123d import Line, Spline, ThreePointArc, Wire
    from make_centerline import _v, geometry

    g = geometry(rot_z=BELL_ROT_Z, end_dy=BRANCH1_END_DY, arc_r=BRANCH1_ARC_R)
    t0, t1 = g["branch_tan"]
    a0, am, a1 = g["arc"]
    edges = [Spline(*[_v(p) for p in g["branch"]], tangents=(_v(t0), _v(t1)), tangent_scalars=(1.0, 1.0)), ThreePointArc(_v(a0), _v(am), _v(a1))]
    l0, l1 = g["line"]
    u = (l1 - l0) / np.linalg.norm(l1 - l0)
    base = g["c"] + BRANCH1_END_DY * np.array([-u[1], u[0]])
    rest = BRANCH1_END_S - float((l0 - base) @ u)
    edges.append(Line(_v(l0), _v(l0 + rest * u)))
    return Wire(edges)


def branch1_wall():
    """1番管の壁(設計の座標)。bell03 の 1番管と同じ作り方(bell_place.build_bell)で、末端の直線を組立の姿勢(Z 軸まわり BELL_ROT_Z)で
    +X に向ける(make_centerline の rot_z。2026-12-13 ユーザー指示: 1番管の細端を +X に。bell03 は ASSEMBLY_ROT_Z = 15° の姿勢で +X)。"""
    import bell03_surface as BS
    import numpy as np
    from claude_cad.vss import variable_pipe_wall
    from make_mensur import X_END, diameter

    import bell_place as BP

    cl = BS.centerline()
    bcl = branch1_wire()
    l0b = cl.length
    Lb = np.linspace(l0b, l0b + bcl.length, 401)
    Db = diameter(np.minimum(Lb, X_END))
    bwall, _ = variable_pipe_wall(bcl, Lb - l0b, Db, BP.WALL, method="sweep")
    return bwall


F3_CENTERLINE_ONLY = False  # F 管 3 を芯線だけ表示する(2026-12-13 管に戻した)


def _cached(tag: str, fn, params=()):
    """部品をキャッシュ(shape_cache、output/cache/)から読む。作るときに実際に使った関数のソース・値が変わったときだけ作り直す
    (2026-12-13 ユーザー指示: 表示を速く)。"""
    from shape_cache import cached

    return cached(f"a103_{tag}", list(params), __file__, fn)


def bore_cone(bore_r, z0, z1):
    """植込の内面(= ローターの外面)のテーパの円錐(Z 軸、z0〜z1、半径 bore_r(z))。枝管の、内面より内側へ飛び出した分を切り取る型
    (2026-12-19 ユーザー指示「植込(valve)の内面に飛び出している枝管をロータ径に対応した円錐で切り取る」)。"""
    from build123d import Align, Cone, Pos

    return Pos(0, 0, z0) * Cone(bore_r(z0), bore_r(z1), z1 - z0, align=(Align.CENTER, Align.CENTER, Align.MIN))


def _cut(shape, tool):
    out = shape - tool
    return out.solids()[0] if len(out.solids()) == 1 else out


def _valves123() -> dict:
    import valve_row as VR  # model202611 の植込の並び(cad/valves)

    out = {}
    for name in ("valve3", "valve2", "valve1"):
        case, ks, names = VR.place_unit(VR.VALVES[name], mirror_stopper=name in VR.MIRROR_STOPPER)
        out[f"{name}_case"] = case
        if name in LEFT_TO_PLUS_Y:
            ks = [left_knuckle_plus_y(VR.VALVES[name], n) if n.endswith("_45") else k for n, k in zip(names, ks)]
        sys.path.insert(0, str(ROOT / "cad/rotor/ocp"))
        import rotor as RO
        from build123d import Pos

        cone = Pos(VR.VALVES[name], 0, 0) * bore_cone(RO.bore_r, RO.Z0, RO.Z1)  # ローターの範囲(Z 5〜46)の内面
        ks = [_cut(k, cone) for k in ks]
        out.update({f"{name}_{n}": k for n, k in zip(names, ks)})
        for kn, fl, ins in FERRULES.get(name, []):
            out[f"{name}_ferrule_{kn.removeprefix('knuckle_')}"] = ferrule_on(VR.VALVES[name], kn, fl, ins)
    return out


def _valve4(rot_pos: float) -> dict:
    T = v4_transform()
    c, _ = V4.case()
    out = {"valve4_case": T * c, "valve4_rotor": T * V4.rotor(rot_pos, V4_NOTCH_DIR_WORLD - V4_ROT), "valve4_revolver": T * V4.revolver(rot_pos, V4_NOTCH_DIR_WORLD - V4_ROT), "valve4_cap": T * V4.cap()}
    out.update({f"valve4_{k}": T * v for k, v in V4.stopper4(V4_NOTCH_DIR_WORLD - V4_ROT).items()})  # 第 4 専用のストッパー(60° 用、2026-12-19)
    out["valve4_inner_cap"] = T * V4.inner_cap()  # 内ブタ(2026-12-19)
    no_of = {v: k for k, v in PORT_NO.items()}
    for n, s in V4.stubs().items():
        i = no_of[n]
        if i in BENT:
            toward, up = BENT[i]
            s, _ = V4.bent_knuckle(n, toward - V4_ROT, up)
            out[f"valve4_knuckle_{i}_{n}"] = T * s
            if i in V4_FERRULES:
                f, _ = V4.bent_knuckle(n, toward - V4_ROT, up, ferrule_l=V4_FERRULES[i][0], ferrule_insert=V4_FERRULES[i][1])
                out[f"valve4_ferrule_{i}_{n}"] = T * f
        elif i in BENT_PLANAR:
            bend, corner, l2, _, _ = _planar_bend(i)
            s, _ = V4.bent_knuckle(n, 0.0 - V4_ROT, True, bend=bend, corner=corner, l2=l2)
            out[f"valve4_knuckle_{i}_{n}"] = T * s
        else:
            out[f"valve4_port_{i}_{n}"] = T * s
    cone = T * bore_cone(V4.bore_r, V4.Z0, V4.Z1)  # 内面より内側へ飛び出した枝管を切り取る(2026-12-19)
    for k in [k for k in out if k.startswith(("valve4_knuckle_", "valve4_port_"))]:
        out[k] = _cut(out[k], cone)
    return out


# 部品を作る関数(キャッシュの builder)。build() の中のラムダにすると、build() を 1 行直しただけで全部が作り直しになる
# (shape_cache はラムダを、それを含む関数のソースで代表する)ので、部品ごとにモジュールの関数にする(2026-12-13)。
def _b_valve4(rot_pos):
    return _valve4(rot_pos)


def _b_tube(name):
    import tubes

    return getattr(tubes, name)()[0]


SHOW_BB_SLIDE_OUTER = True  # B♭ 抜差の外管・桂も出す(2026-12-17 ユーザー指示「Bb管抜差しの外管も配置します」。2026-12-13 は見にくいので出さなかった)


def _b_bb_slide():
    import tubes

    out = {k: v for k, v in tubes.v1_bb_slide().items() if k in ("inner", "inner2", "bow")}
    if SHOW_BB_SLIDE_OUTER:
        out.update(bb_slide_outers())
    return out


def bb_slide_outers() -> dict:
    """B♭ 抜差の外管 2 本・桂 2 つ(tubes.v1_bb_slide と同じ組み方: 外管は管体の端に差し込み OUTER_INSERT、つばは頭の側(−Y)、
    d = 0 でつばが桂の中管側の端に当たる。外管の長さ = 中管 + SLIDE_GAP + OUTER_INSERT − 桂の中管側)。
    1 本目は B♭ 管 2(L 字)の先、2 本目は B♭ 管 1 の抜差側の端(BB_SLIDE_INNER2_EXTRA だけ +Y)。"""
    import tubes as T
    from build123d import Pos, Rot

    sys.path.insert(0, str(ROOT / "cad/tubes/ocp"))
    from ferrule import ferrule
    from outer_tube import outer_tube

    _, path = T.v1_bb_out_elbow()
    e = path.end_point()
    on_inner = T.SLIDE_FERRULE_L - T.SLIDE_FERRULE_ON_BOW
    y_b = e.Y - T.SLIDE_GAP - T.BB_SLIDE_INNER_LEN  # 頭管と中管の継ぎ目
    out = {}
    for k, (dx, extra) in enumerate(((0.0, 0.0), (T.SLIDE_PITCH, T.BB_SLIDE_INNER2_EXTRA)), start=1):
        ln = T.BB_SLIDE_INNER_LEN + extra + T.SLIDE_GAP + T.OUTER_INSERT - on_inner
        out[f"outer{k}"] = Pos(e.X + dx, y_b + on_inner, e.Z) * Rot(-90, 0, 0) * outer_tube(ln)  # Z → +Y(つばが頭の側)
        out[f"ferrule{k}"] = Pos(e.X + dx, y_b - T.SLIDE_FERRULE_ON_BOW, e.Z) * Rot(-90, 0, 0) * ferrule(int(T.SLIDE_FERRULE_L))
        print(f"B♭ slide {k}: inner {T.BB_SLIDE_INNER_LEN + extra:g}, outer {ln:g} (y {y_b + on_inner:.3f} -> {y_b + on_inner + ln:.3f})")
    return out


SHOW_V3_BB_SLIDE = True  # 第 3 ローターの B♭ 抜差(model202611 の cad/valves/ocp/valve3_bb3_slide.py と同じ: 頭管 b3bow・中管 68・外管・桂 6+6)。2026-12-17 ユーザー指示「Bb第3抜差しの外管を配置」
V3_BB_INNER_SHORT = 10.0  # 第 3 の B♭ 抜差の中管を短くする量(外管はそのまま)。その長さのムダ管(中管と同じ径)を外管の奥(枝管側)に入れる(2026-12-17 ユーザー指示: 抜くとき頭管がベルスクリューに当たるので)
V3_BB_SLIDE_PULL_CLEAR = "in"  # "in": 差し込んだ姿 d = 0(2026-12-19 ユーザー指示)。それまで 5.0 = 抜いた姿: 中管の先端が外管のつばの面から この値 外へ出る位置(2026-12-17 ユーザー指示「抜差しは外管端面と中管先端が5mm離れる位置に配置」)。None = valve3_bb3_slide の抜き量 d


SHOW_VALVE_FERRULES = True  # 植込組立の桂(L8、飾り線は両側、幅の中央を継ぎ目に)とレバー支持台(2026-12-17 ユーザー指示「植込組立のレベルになりますが、桂を配置します」「レバー支持台も配置します」)
VALVE_FERRULE_L = 8
VALVE_FERRULE_L_BY = {"v4_3_f_tube_1": 16.0}  # 長さを変える桂(2026-12-18 ユーザー指示「桂の長さを16mmにする」: 第 4 レバーホルダの付く F管1 の桂)
VALVE_FERRULE_OVER = 4.0  # 桂が継ぎ目から上流(植込の枝管)の側にかぶる長さ。残りは下流(管)の側(2026-12-18 ユーザー指示「V4枝管にかぶる距離は4mm」。L8 では幅の中央が継ぎ目で同じ)
# 植込どうしの継ぎ目(model202611 の valve12_ferrules.FIXED と同じ): 名前 → (点, 管軸)
VALVE_FIXED_JOINTS = {
    "v12_F": ((17.5, 10.0, 17.0), (1.0, 0.0, 0.0)),
    "v12_B": ((17.5, 10.0, 34.0), (1.0, 0.0, 0.0)),
    "v23_F": ((-17.5, 10.0, 17.0), (1.0, 0.0, 0.0)),
    "v23_B": ((-17.5, 10.0, 34.0), (1.0, 0.0, 0.0)),
}
# 管の芯線の端の継ぎ目(植込の枝管の端): 名前 → (tubes の関数, 端 0/1)。第 1 の B♭ 右(B♭ 管 2)と第 4 の 5 番(主管補助管)は前からある(FERRULES・V4_FERRULES)
VALVE_TUBE_JOINTS = {
    "v3_f_tube_1": ("v4_to_v3_f", 1.0), "v3_bb_tube_3": ("v4_to_v3_bb", 1.0), "v1_f_tube_3a": ("f_tube_3", 1.0),
    "v4_1_bb_tube_1": ("bb_tube_1", 1.0), "v4_2_branch2": ("branch2_centerline", 1.0), "v4_3_f_tube_1": ("v4_to_v3_f", 0.0),
    "v4_4_bb_tube_3": ("v4_to_v3_bb", 0.0), "v4_6_f_tube_4": ("f_tube_2", 0.0),
}
LEVER_ON = ("v12_F", "v23_F")  # レバー支持台(cad/lever_base)を付ける桂(model202611 と同じ)
LEVER_BASE_BAR_L = 33.5  # レバー支持台の板の長さ(cad/lever_base は 9)。2026-12-17 ユーザー指示「レバー支持台のZ面板の長さを伸ばします。その孔のY位置とベル内円との関係がmodel202611とほぼ同じになるように」: 孔の y − ベルの曲げ内側の円(+Y 側、孔と同じ x)の y が model202611(−52.17・−50.89)と同じになる長さは x +17.5 で 34.36、−17.5 で 33.08(ベルが +Y へ 25、+X へ 5 動いた分)→ 間の 33.5(ずれ −0.86・+0.42)


def valve_joints() -> dict:
    """植込組立の継ぎ目: 名前 → (点, 単位の管軸)。管は芯線だけ作る(_tube を仮の箱にして速く)。"""
    import numpy as np
    import tubes as T
    from build123d import Box, Wire

    js = {k: (np.array(p), np.array(t)) for k, (p, t) in VALVE_FIXED_JOINTS.items()}
    keep = T._tube, T._sweep_tube
    T._tube = lambda edges: (Box(1, 1, 1), Wire(edges))
    T._sweep_tube = lambda *a, **k: Box(1, 1, 1)
    try:
        for k, (fn, u) in VALVE_TUBE_JOINTS.items():
            r = getattr(T, fn)()
            w = r if isinstance(r, Wire) else r[1]
            js[k] = (np.array(tuple(w.position_at(u))), np.array(tuple(w.tangent_at(u))))
    finally:
        T._tube, T._sweep_tube = keep
    return js


SHOW_LEVER4_HOLDER = True  # 第 4 レバーホルダ(2026-12-17 ユーザー指示「第4レバーのホルダーを設計します。…V4の5番ポート、F管1につながる桂の−Z側に置きます」)
LEVER4_HOLDER_BACK = 4.0  # コの字の背面(底の板の外面)から開いた側へ 4 の位置を、桂(L16)の幅の中央にそろえる(2026-12-18 ユーザー指示)。それまで: 本体の中央を真下 → 3.7 → 4 → 内側の面を中心に → +1
LEVER4_HOLDER_SHIFT = 2.0  # ホルダ(掴む部分も)を桂の管軸に沿って V4 から離れる向き(F管1 の側)へ動かす量(2026-12-18 ユーザー指示: 4 → 2)
LEVER4_HOLDER_DZ = -1.0  # 上面を桂の下端から下げる量(2026-12-18 ユーザー指示「Zを1mm下げる」→「Zは3mm下げる」→「ホルダのZを2mm上げる」)
LEVER4_GRIP_W, LEVER4_GRIP_T = 8.0, 8.0  # 掴む部分の正方形: 横の幅(ホルダの奥行きと同じ向き)・桂の軸方向の厚さ
LEVER4_GRIP = True  # ホルダの +Z 側の、桂を掴む部分(正方形 8 × 8 を押し出して桂の外面で切る。2026-12-18 に lever_base の C から変更)
LEVER4_HOLDER_JOINT = "v4_3_f_tube_1"  # ユーザーの「5番ポート」= F管1 の桂(コードの番号では 3。2026-12-17 確認)


SHOW_LEVER4_LINE = True  # 第 4 レバーの芯線の、指板が付く直線(2026-12-18 ユーザー指示)
# 202611 の第 4 レバーの直線(cad/lever/ocp/lever4.centerline の最初の辺、z 40): 先端 (48.562, 62.635) → 円弧の側の端 (40.955, 46.321)、長さ 18
# (scratch l4line.py で valve12_ferrules.lever_parts と lever4_holder.pivot から)。第 1 レバーの +Y 先端(指板)は 202611 → a103 で
# +Y に 24.5 だけ平行移動(レバー支持台の板 9 → 33.5)なので、直線も同じだけずらす(第 1 レバーの +Y 先端から見て同じ位置)
LEVER4_LINE_202611 = ((48.562, 62.635), (40.955, 46.321))
LEVER1_SHIFT_202611 = (0.0, 24.5)  # 第 1 レバーの指板の、202611 → a103 の移動(XY)


LEVER4_HOLDER_GAP = 13.0  # 第 4 レバーホルダのコの字の内幅(2026-12-19 ユーザー指示「ホルダのコの内幅を18->13とする」。model202611 は 18)
LEVER4_PLANE_UP = 5.0  # 第 4 レバーの 2 本の直線の面を、内幅 18 のときの溝の中央から +Z へ(2026-12-19 ユーザー指示「第4レバーの2本の直線が属する平面をz方向に+5する」)


def _l4h():
    """cad/lever_holder の lever4_holder を、a103 の中だけ内幅 LEVER4_HOLDER_GAP にして返す(ホルダの上面は桂の下端のまま、溝の中央が上がる)。"""
    sys.path.insert(0, str(ROOT / "cad/lever_holder/ocp"))
    import lever4_holder as L4H

    L4H.GAP = LEVER4_HOLDER_GAP
    return L4H


def lever4_groove_z():
    """第 4 レバーホルダの溝(内幅)の中央の z(_b_lever4_holder と同じ決め方: 上の足の上面 = 桂の下端 + LEVER4_HOLDER_DZ)。"""
    sys.path.insert(0, str(ROOT / "cad/tubes/ocp"))
    import ferrule as FE

    L4H = _l4h()
    p, _ = valve_joints()[LEVER4_HOLDER_JOINT]
    return float(p[2] - FE.OD / 2 + LEVER4_HOLDER_DZ - (L4H.GAP / 2 + L4H.T))


def lever4_plane_z():
    """第 4 レバーの芯線の面: 内幅 18 のときの溝の中央(上の足の上面 − 12)から LEVER4_PLANE_UP 上(2026-12-19。内幅 13 の溝の中央より 2.5 上)。"""
    sys.path.insert(0, str(ROOT / "cad/tubes/ocp"))
    import ferrule as FE

    L4H = _l4h()
    p, _ = valve_joints()[LEVER4_HOLDER_JOINT]
    return float(p[2] - FE.OD / 2 + LEVER4_HOLDER_DZ - (18.0 / 2 + L4H.T) + LEVER4_PLANE_UP)


LEVER4_ARC_R = 5.0  # 指板の直線から曲がる円弧の半径(2026-12-18 ユーザー指示「円弧はR10程度はほしい」→ 同日「平面内Rを小さくして指板側の直線量を増やす」で 5)
LEVER4_DOWN_R = 10.0  # 最後の直線(E へ)を、それを含む鉛直の面の中で −Z へ 90° 曲げる円弧の半径。曲がりの終わりは E の真下(2026-12-18 ユーザー指示)
# −Z へ曲げた先の直線: 2(2026-12-18 ユーザー指示「2mm程度」)→ 端を第 4 の回転子の、足と反対(ボス側)の端面の高さにそろえる(同日ユーザー指示)


def lever4_end_z():
    """第 4 レバーの −Z の端の z = 第 4 の回転子の腕の先のボスの先の面(ボス側の端面 − PIN_RAISE)のワールドの z。
    回転子側のベアリングの玉はこの面に乗るので、レバー側の玉も同じ高さになり、連絡棒は水平(2026-12-18 ユーザー指示「連絡棒は傾かないように」。
    それまではボス側の端面 z 15.0 で、ボスの 0.5 だけ棒が傾いていた)。"""
    sys.path.insert(0, str(ROOT / "cad/rotor/ocp"))
    import revolver as RV

    return V4_Z + V4.Z0 - V4.SHAFT_LEN - V4.REVOLVER_OVER - RV.PIN_RAISE
LEVER4_KEY_TUBE_OD, LEVER4_KEY_TUBE_ID = 5.0, 3.0  # 第 4 レバーの鍵管(2026-12-18 ユーザー指示「φ5x3」、202611 と同じ)。レバーの丸棒は外径で切る
LEVER4_ROD_D = 4.0  # 第 4 レバーの丸棒の径(芯線に沿ってスイープ。2026-12-18 ユーザー指示「φ4でスイープ」)
LEVER4_TURN = 100.0  # 第 4 レバーの指板の直線から円弧の後の直線への曲げ角(鋭角側で 180 − これ)。2026-12-18 ユーザー指示 90 → 100(鋭角側 80)。前は 107.82(72.18)。None なら最後の直線は (V4_X, 軸の y) を通る
LEVER4_STRAIGHT_EXT = 10.0  # 円弧の後の直線(+X へ向かう)を、(V4_X, 軸の y) から同じ向きにさらに延ばす長さ(2026-12-18 ユーザー指示「+X方向の長さを直線部で10mm伸ばす」)
LEVER4_PASS = 2.5  # 芯線がホルダの軸(R4 の中心)の +Y 側を通る距離(2026-12-18 ユーザー指示)


def lever4_pivot_xy():
    """第 4 レバーホルダの軸(R4 の中心)の XY(_b_lever4_holder の pv と同じ決め方)。"""
    import numpy as np

    sys.path.insert(0, str(ROOT / "cad/lever_holder/ocp"))
    L4H = _l4h()

    p, t = valve_joints()[LEVER4_HOLDER_JOINT]
    t = np.array([t[0], t[1]]) / np.hypot(t[0], t[1])
    L = VALVE_FERRULE_L_BY.get(LEVER4_HOLDER_JOINT, VALVE_FERRULE_L)
    o = np.array([p[0], p[1]]) + (L / 2 - VALVE_FERRULE_OVER - LEVER4_HOLDER_BACK + LEVER4_HOLDER_SHIFT) * t
    return o + L4H.HEIGHT * t


def lever4_path():
    """第 4 レバーの芯線(平面図、z = lever4_plane_z())。2026-12-18 ユーザー指示:
    ピンクの直線(指板の直線。先端はそのまま、−Y 側は短くしてよい)→ 円弧 R LEVER4_ARC_R(反時計回り)→ 直線 → 終点 E。
    芯線はホルダの軸の +Y 側を LEVER4_PASS だけ離れて通る: 円弧が軸まわりの半径 LEVER4_PASS の円に外から接する(円弧の中心が軸から R + PASS)。
    LEVER4_TURN が None のとき: 最後の直線が (V4_X, 軸の y) を通るよう、その向きを二分法で決める。
    LEVER4_TURN が角度のとき(同日「2つの直線間の角度を90度」): 最後の直線はピンクの直線を反時計回りに LEVER4_TURN 回した向き。円弧の中心は
    ピンクの直線から R の平行線と、軸まわりの半径 R + PASS の円の交点(+Y 側)。最後の直線は x = V4_X まで。
    どちらもそこから LEVER4_STRAIGHT_EXT 延ばした点が E。返り値: 先端 A、円弧の始点 T1、円弧の中心 Ce、円弧の終点 T2、終点 E、軸 C(すべて XY)。"""
    import numpy as np

    C = lever4_pivot_xy()
    A = np.array(LEVER4_LINE_202611[0]) + LEVER1_SHIFT_202611
    B = np.array(LEVER4_LINE_202611[1]) + LEVER1_SHIFT_202611
    v = (B - A) / np.linalg.norm(B - A)
    n = np.array([-v[1], v[0]])  # 反時計回りの円弧の中心の側
    R = LEVER4_ARC_R
    if LEVER4_TURN is not None:
        t = math.radians(LEVER4_TURN)
        w = np.array([v[0] * math.cos(t) - v[1] * math.sin(t), v[0] * math.sin(t) + v[1] * math.cos(t)])
        q = A + R * n - C  # 中心 = A + R n + s v、|中心 − C| = R + PASS
        b, c = q @ v, q @ q - (R + LEVER4_PASS) ** 2
        disc = b * b - c
        if disc < 0:
            raise ValueError("lever 4 path: the arc cannot reach the pass distance")
        s = -b - math.sqrt(disc)  # 先に当たる方(軸の +Y 側)
        Ce = A + R * n + s * v
        T1 = Ce - R * n
        T2 = Ce - R * np.array([-w[1], w[0]])
        if (T1 - A) @ v <= 0 or abs(w[0]) < 1e-9:
            raise ValueError("lever 4 path: the arc does not fit")
        E = T2 + (V4_X - T2[0]) / w[0] * w
    else:
        E = np.array([V4_X, C[1]])

        def geo(phi):
            w = np.array([math.cos(phi), math.sin(phi)])  # 最後の直線の向き(E へ)
            s, _ = np.linalg.solve(np.array([v, -w]).T, E - A)
            corner = A + s * v
            k = R * math.tan(math.acos(np.clip(v @ w, -1.0, 1.0)) / 2)
            T1, T2 = corner - k * v, corner + k * w
            return T1, T1 + R * n, T2

        f = lambda phi: np.linalg.norm(geo(phi)[1] - C) - (R + LEVER4_PASS)  # noqa: E731
        lo, hi = math.radians(-60.0), math.radians(0.0)
        if f(lo) * f(hi) > 0:
            raise ValueError("lever 4 path: no direction gives the pass distance")
        for _ in range(80):
            m = (lo + hi) / 2
            lo, hi = (lo, m) if f(lo) * f(m) <= 0 else (m, hi)
        T1, Ce, T2 = geo((lo + hi) / 2)
        if (T1 - A) @ v <= 0 or (E - T2) @ (E - T2) <= 0:
            raise ValueError("lever 4 path: the arc does not fit between the finger plate tip and E")
    E = E + LEVER4_STRAIGHT_EXT * (E - T2) / np.linalg.norm(E - T2)  # 円弧の後の直線を同じ向きに延ばす
    return A, T1, Ce, T2, E, C


def _b_lever4_line():
    import numpy as np
    from build123d import Edge, Vector, Wire

    z = lever4_plane_z()
    A, T1, Ce, T2, E, C = lever4_path()
    V = lambda q: Vector(float(q[0]), float(q[1]), z)  # noqa: E731
    mid = Ce + LEVER4_ARC_R * ((T1 + T2) / 2 - Ce) / np.linalg.norm((T1 + T2) / 2 - Ce)
    d = (E - T2) / np.linalg.norm(E - T2)
    rd = LEVER4_DOWN_R
    if np.linalg.norm(E - T2) < rd:
        raise ValueError("lever 4 path: the last straight is shorter than the down-bend radius")
    S = E - rd * d  # 鉛直の曲がりの始まり(残りの直線の終わり)
    cd = Vector(float(S[0]), float(S[1]), z - rd)  # 曲がりの中心
    md = cd + Vector(float(d[0]), float(d[1]), 0) * (rd * math.sqrt(0.5)) + Vector(0, 0, rd * math.sqrt(0.5))
    Dn = Vector(float(E[0]), float(E[1]), z - rd)  # 曲がりの終わり(E の真下、−Z を向く)
    edges = [Edge.make_line(V(A), V(T1)), Edge.make_three_point_arc(V(T1), V(mid), V(T2))]
    if np.linalg.norm(S - T2) > 1e-6:
        edges.append(Edge.make_line(V(T2), V(S)))
    edges.append(Edge.make_three_point_arc(V(S), md, Dn))
    down = Dn.Z - lever4_end_z()  # −Z を向いた先の直線の長さ
    Dl = Dn - Vector(0, 0, down)
    if down > 1e-6:
        edges.append(Edge.make_line(Dn, Dl))
    w = Wire(edges)
    a0, a1 = (math.degrees(math.atan2(*(q - Ce)[::-1])) for q in (T1, T2))
    near = C + LEVER4_PASS * (Ce - C) / np.linalg.norm(Ce - C)
    print(f"lever 4 line at z {z:.3f}: finger-plate straight ({A[0]:.3f}, {A[1]:.3f}) -> ({T1[0]:.3f}, {T1[1]:.3f}) length {np.linalg.norm(T1 - A):.3f} "
          f"(was {np.linalg.norm(np.subtract(*LEVER4_LINE_202611)):.3f}); arc R {LEVER4_ARC_R:g} centre ({Ce[0]:.3f}, {Ce[1]:.3f}) {a0:.2f} -> {a1:.2f} deg, "
          f"passes {LEVER4_PASS:g} from the holder axis ({C[0]:.3f}, {C[1]:.3f}) at ({near[0]:.3f}, {near[1]:.3f}); "
          f"straight ({T2[0]:.3f}, {T2[1]:.3f}) -> ({S[0]:.3f}, {S[1]:.3f}) length {np.linalg.norm(S - T2):.3f} (toward E ({E[0]:.3f}, {E[1]:.3f}), "
          f"direction {math.degrees(math.atan2(*(E - T2)[::-1])):.3f} deg from +X); down-bend R {rd:g} in the vertical plane of that straight -> "
          f"({Dn.X:.3f}, {Dn.Y:.3f}, {Dn.Z:.3f}) facing -Z, then straight {down:.3f} -> ({Dl.X:.3f}, {Dl.Y:.3f}, {Dl.Z:.3f}); total {w.length:.3f}")
    return w


def _b_lever4_rod():
    """第 4 レバーの丸棒: 芯線(_b_lever4_line)に沿って ⌀LEVER4_ROD_D の円をスイープ(先端の面は芯線に直交)。"""
    from build123d import Circle, Plane, sweep

    w = _b_lever4_line()
    e0 = w.edges()[0]
    prof = Plane(origin=e0 @ 0, z_dir=e0 % 0) * Circle(LEVER4_ROD_D / 2)
    s = sweep(prof, path=w, transition=__import__("build123d").Transition.RIGHT)
    L4 = _lever4_202611()
    s = s - L4.tip_cut(w)  # +Y 側の先端の斜めのカット(202611 と同じ: 芯線に 20°、先端で残り 0.5、X の小さい側を取る)
    from build123d import Align, Cylinder, Pos

    c = lever4_pivot_xy()
    s = s - Pos(float(c[0]), float(c[1]), lever4_plane_z()) * Cylinder(LEVER4_KEY_TUBE_OD / 2, 100, align=(Align.CENTER, Align.CENTER, Align.CENTER))  # 鍵管の外面で切る(2026-12-18)
    s = s.solids()[0] if len(s.solids()) == 1 else s
    print(f"lever 4 rod: D {LEVER4_ROD_D:g} swept along the centreline ({w.length:.3f}), tip cut {L4.TIP_ANGLE:g} deg / {L4.TIP_T:g}, valid {s.is_valid}, volume {s.volume:.3f}")
    return s


def _lever4_202611():
    sys.path.insert(0, str(ROOT / "cad/lever/ocp"))
    import lever4 as L4

    return L4


def _b_lever4_key_tube():
    """第 4 レバーの鍵管(2026-12-18 ユーザー指示「鍵管を足す。φ5x3」): 外径 LEVER4_KEY_TUBE_OD 5・内径 3 の管。202611(cad/lever/ocp/key_tube.py)と同じく、
    軸はホルダの軸(R4 の中心、Z 向き)、長さはホルダの溝の内のり(GAP 18)、中央は溝の中央(レバーの芯線の面)。"""
    from build123d import Align, Cylinder, Pos

    sys.path.insert(0, str(ROOT / "cad/lever_holder/ocp"))
    L4H = _l4h()

    c = lever4_pivot_xy()
    al = (Align.CENTER, Align.CENTER, Align.CENTER)
    at = Pos(float(c[0]), float(c[1]), lever4_groove_z())  # 溝の中央に溝の内幅の長さ(2026-12-19 レバーの面が溝の中央から外れたので)
    k = at * (Cylinder(LEVER4_KEY_TUBE_OD / 2, L4H.GAP, align=al) - Cylinder(LEVER4_KEY_TUBE_ID / 2, L4H.GAP, align=al))
    print(f"lever 4 key tube: D {LEVER4_KEY_TUBE_OD:g} / {LEVER4_KEY_TUBE_ID:g}, length {L4H.GAP:g}, axis ({c[0]:.3f}, {c[1]:.3f}), "
          f"z {lever4_groove_z() - L4H.GAP / 2:.3f}..{lever4_groove_z() + L4H.GAP / 2:.3f} (lever plane z {lever4_plane_z():.3f}); valid {k.is_valid}")
    return k


def _b_lever4_finger_plate():
    """第 4 指板(+Y 側)。形は 202611(cad/lever/ocp/lever4.finger_plate: 長円 25 × 14 を ⌀30 の円筒面に貼って板厚 1.5、丸棒の +X 側に接する)。
    位置(2026-12-18 ユーザー指示「直線部のみに指板が乗るように、板の位置を+Y側へずらす」): 202611 と同じく、直線と円弧の継ぎ目から
    FP_GAP = 1 の所から +Y 側へ FP_L = 25(指板の先端は丸棒の先端より 26 − 直線 だけ先)。それまでは丸棒の先端と指板の先端の差を 202611 と同じ 8 に。"""
    import numpy as np
    from build123d import Edge, Vector, Wire

    L4 = _lever4_202611()
    z = lever4_plane_z()
    A, T1, *_ = lever4_path()
    j = T1
    fp, _ = L4.finger_plate(Wire([Edge.make_line(Vector(float(A[0]), float(A[1]), z), Vector(float(j[0]), float(j[1]), z))]))
    sl = float(np.linalg.norm(T1 - A))
    lo = sl - L4.FP_GAP  # 指板の低い側の端の、先端から直線に沿った距離
    print(f"lever 4 finger plate: {L4.FP_L:g} x {L4.FP_W:g} on D {L4.FP_CYL_D:g}, t {L4.FP_T:g}; tip {L4.FP_GAP + L4.FP_L - sl:.3f} beyond the rod tip, "
          f"low end {lo:.3f} from the rod tip along the straight (the straight is {np.linalg.norm(T1 - A):.3f}); valid {fp.is_valid}")
    return fp


SHOW_LEVER4_LINK = True  # 第 4 の回転子と第 4 レバーの末端を、ベアリングと連絡棒でつなぐ(2026-12-18 ユーザー指示)


def _b_lever4_link():
    """第 4 の回転子と第 4 レバーをベアリングと連絡棒でつなぐ(2026-12-18 ユーザー指示「回転子のベアリングは足の長い方に接続する」)。
    部品は 202611 と同じ(cad/lever_bearing/ocp/bearing.py の玉 ⌀5(上下 0.5 カット)と外輪+軸(軸 ⌀5、球の中心から 12)、⌀3 の連絡棒、
    bearing_on_valve2._link_shapes の、2 つの外輪+軸を球の中心を結ぶ直線へ回してその間を棒でつなぐ作り)。
    - 回転子側 A: 足のある腕の先の円筒(組立で V4_NOTCH_DIR_WORLD の向き、軸から PIN_DIST)の軸の上。回転子は −Z 向きなので、
      玉の +Z のカットの面をボスの先の面(ボス側の端面 − PIN_RAISE)に合わせる(202611 の上下を反転)。
    - レバー側 B: レバーの −Z の末端の下。玉の +Z のカットの面をレバーの末端に合わせる(202611 の lever_end と同じ関係)。
    - 連絡棒はまっすぐ(202611 の第 4 のくの字ではない)。レバーの末端もボスの先の面の高さなので、A と B は同じ高さで棒は水平。"""
    import numpy as np
    from build123d import Pos

    sys.path.insert(0, str(ROOT / "cad/lever_bearing/ocp"))
    import bearing as BR
    import bearing_on_valve2 as BV
    import revolver as RV

    ang = math.radians(V4_NOTCH_DIR_WORLD + V4_REST_ROT + V4_LINK_ARM)  # 静止のときの、つなぐ腕の向き
    z_boss = lever4_end_z()  # ボスの先の面
    a = np.array([V4_X + RV.PIN_DIST * math.cos(ang), V4_Y + RV.PIN_DIST * math.sin(ang), z_boss - BR.BALL_H])
    A_, _, _, _, E, _ = lever4_path()
    b = np.array([E[0], E[1], lever4_end_z() - BR.BALL_H])
    la, lb = Pos(*a), Pos(*b)
    oa, ob, rod = BV._link_shapes(la, lb)
    # 外輪+軸の ⌀5 の軸の二面カット(Z の幅 4、2026-12-18 ユーザー指示)は、共通のベアリング(cad/lever_bearing の bearing.ROD_FLAT_W)に入れた(2026-12-20)。
    # 連絡棒は水平なので軸も水平、外輪(±OUTER_H 1.25)はそのまま

    d = float(np.linalg.norm(b - a))
    print(f"lever 4 link: rotor-side ball A {np.round(a, 3).tolist()} (arm {"with the foot" if V4_LINK_ARM == 0 else "without the foot"} at {math.degrees(ang):g} deg with the rotor at {V4_REST_ROT:g}, {RV.PIN_DIST:g} from the rotor axis; "
          f"ball face on the boss z {z_boss:.3f}), lever-side ball B {np.round(b, 3).tolist()} (under the lever end z {lever4_end_z():.3f}); "
          f"A-B {d:.3f}, link rod D {BV.LINK_D:g} length {d - 2 * BR.ROD_END:.3f}, "
          f"plan direction {math.degrees(math.atan2(b[1] - a[1], b[0] - a[0])):.3f} deg, slope {math.degrees(math.asin((b[2] - a[2]) / d)):.3f} deg")
    return {"valve4_lever_bearing_ball": la * BR.bearing(), "valve4_lever_bearing_outer": oa,
            "lever4_bearing_ball": lb * BR.bearing(), "lever4_bearing_outer": ob, "lever4_link_rod": rod}


LEVER4_MOVES = ("lever4_line", "lever4_rod", "lever4_finger_plate", "lever4_bearing_ball")  # 第 4 レバーと一緒に鍵管の軸のまわりに回る
ROTOR4_MOVES = ("valve4_rotor", "valve4_revolver", "valve4_lever_bearing_ball")  # ローターと一緒に V4 の軸のまわりに回る


def lever4_press_angle(rotor_deg: float, steps: int = 121) -> float:
    """第 4 の四節リンク(2026-12-18 ユーザー指示「4レバーの動きを確認。ローターは60度回転して…ストッパーゴムに回転子の足が当たって止まります」):
    回転子の玉の中心 A は V4 の軸のまわり(半径 PIN_DIST)、レバーの玉の中心 B は鍵管の軸 P のまわり、|AB| は一定(連絡棒、平面の中。A・B は同じ高さ)。
    ローターを rotor_deg(反時計回りが +、F の位置 ROT_F = +60)回したときのレバーの回転角(度、反時計回りが +)。B は 0 から連続にたどる。"""
    import numpy as np

    sys.path.insert(0, str(ROOT / "cad/rotor/ocp"))
    import revolver as RV

    V, P = np.array([V4_X, V4_Y]), lever4_pivot_xy()
    a0 = math.radians(V4_NOTCH_DIR_WORLD + V4_REST_ROT + V4_LINK_ARM)
    A0 = V + RV.PIN_DIST * np.array([math.cos(a0), math.sin(a0)])
    B0 = np.array(lever4_path()[4])
    L, rB = np.linalg.norm(B0 - A0), np.linalg.norm(B0 - P)
    b0 = prev = math.atan2(*(B0 - P)[::-1])
    for th in np.linspace(0.0, math.radians(rotor_deg), steps)[1:]:
        A = V + RV.PIN_DIST * np.array([math.cos(a0 + th), math.sin(a0 + th)])
        d = np.linalg.norm(A - P)
        c = (rB**2 + d**2 - L**2) / (2 * rB * d)
        if abs(c) > 1:
            raise ValueError(f"lever 4 linkage locks at rotor {math.degrees(th):.2f} deg")
        base, h = math.atan2(*(A - P)[::-1]), math.acos(c)
        prev = min((base + h, base - h), key=lambda x: abs((x - prev + math.pi) % (2 * math.pi) - math.pi))
    return math.degrees((prev - b0 + math.pi) % (2 * math.pi) - math.pi)


def lever4_pressed(parts, rotor_deg: float):
    """parts の第 4 レバーとローターまわりを、ローター rotor_deg の姿勢へ動かした [(名前, 形)](連絡棒・外輪+軸は作り直す)。"""
    import numpy as np
    from build123d import Axis, Pos

    sys.path.insert(0, str(ROOT / "cad/lever_bearing/ocp"))
    import bearing_on_valve2 as BV

    phi = lever4_press_angle(rotor_deg)
    P = lever4_pivot_xy()
    ax_l = Axis((float(P[0]), float(P[1]), 0.0), (0, 0, 1))
    ax_r = Axis((V4_X, V4_Y, 0.0), (0, 0, 1))
    d = dict(parts)
    out = {}
    for n in LEVER4_MOVES:
        out[n] = d[n].rotate(ax_l, phi)
    for n in ROTOR4_MOVES:
        out[n] = d[n].rotate(ax_r, rotor_deg)
    a, b = out["valve4_lever_bearing_ball"].center(), out["lever4_bearing_ball"].center()
    oa, ob, rod = BV._link_shapes(Pos(a.X, a.Y, a.Z), Pos(b.X, b.Y, b.Z))

    out["valve4_lever_bearing_outer"], out["lever4_bearing_outer"], out["lever4_link_rod"] = oa, ob, rod
    tip0 = np.array(lever4_path()[0])
    r = tip0 - P
    c, s_ = math.cos(math.radians(phi)), math.sin(math.radians(phi))
    tip1 = P + np.array([c * r[0] - s_ * r[1], s_ * r[0] + c * r[1]])
    print(f"lever 4 pressed: rotor {rotor_deg:+g} deg -> lever {phi:+.3f} deg about the key tube axis ({P[0]:.3f}, {P[1]:.3f}); "
          f"lever tip ({tip0[0]:.3f}, {tip0[1]:.3f}) -> ({tip1[0]:.3f}, {tip1[1]:.3f}), travel {np.linalg.norm(tip1 - tip0):.3f}; |AB| {(b - a).length:.3f}")
    return [(n, out.get(n, sh)) for n, sh in parts]


def _b_lever4_holder():
    """第 4 レバーホルダ: コの字は model202611 と同じ(cad/lever_holder/ocp/lever4_holder.lever4_holder、溝の内のり 18、厚さ 3、高さ 11、奥行き 8)。
    置き方(2026-12-17 ユーザー指示):
    - コの字の開き(単品の +Y)= 桂の管軸の、F管1 へ向く向き。溝の向き(単品の Z)= ワールドの Z(第 4 レバーの軸は鉛直)。
    - 平面では、コの字の背面から開いた側へ LEVER4_HOLDER_BACK の位置を桂の幅の中央にそろえる。
    - 高さ: 202611 の溝の中央 z 40 では上の足が桂と重なるので、上の足の上面を桂の下端(中心 z − 外径/2)に接触させる(幅は変えず、溝の中央が下がる)。"""
    import numpy as np
    from build123d import Location, Plane, Vector

    sys.path.insert(0, str(ROOT / "cad/lever_holder/ocp"))
    sys.path.insert(0, str(ROOT / "cad/tubes/ocp"))
    import ferrule as FE
    L4H = _l4h()

    p, t = valve_joints()[LEVER4_HOLDER_JOINT]
    t = np.array([t[0], t[1], 0.0]) / np.hypot(t[0], t[1])
    z_top = p[2] - FE.OD / 2 + LEVER4_HOLDER_DZ
    zc = z_top - (L4H.GAP / 2 + L4H.T)
    L = VALVE_FERRULE_L_BY.get(LEVER4_HOLDER_JOINT, VALVE_FERRULE_L)
    o = np.array([p[0], p[1], zc]) + (L / 2 - VALVE_FERRULE_OVER - LEVER4_HOLDER_BACK + LEVER4_HOLDER_SHIFT) * t  # 単品の y = 0(背面)。桂の中央は継ぎ目 + (L/2 − OVER)
    h = Location(Plane(origin=Vector(*o), x_dir=Vector(*np.cross(t, [0.0, 0.0, 1.0])), z_dir=Vector(0, 0, 1))) * L4H.lever4_holder()
    if LEVER4_GRIP:  # 桂を掴む部分(2026-12-18 ユーザー指示でデザイン変更: Z 方向で見て幅 8・桂の軸方向の厚さ 8 の正方形を、ホルダの上面から +Z へ押し出し、桂の外面で切り取る)
        from build123d import Align, Box, Cylinder

        sys.path.insert(0, str(ROOT / "cad/tubes/ocp"))
        fc = np.array(p, float) + (L / 2 - VALVE_FERRULE_OVER + LEVER4_HOLDER_SHIFT) * t  # 掴む部分の中央(桂の中央から LEVER4_HOLDER_SHIFT)
        hgt = fc[2] - z_top  # 上面から桂の中心の高さまで押し出せば、その上は桂の中(切り取られる)
        side = np.cross(t, [0.0, 0.0, 1.0])
        bl = Location(Plane(origin=Vector(fc[0], fc[1], z_top), x_dir=Vector(*side), z_dir=Vector(0, 0, 1)))
        blk = bl * Box(LEVER4_GRIP_W, LEVER4_GRIP_T, hgt, align=(Align.CENTER, Align.CENTER, Align.MIN))
        cyl = Location(Plane(origin=Vector(*(fc - 20.0 * t)), z_dir=Vector(*t))) * Cylinder(FE.OD / 2, 40.0, align=(Align.CENTER, Align.CENTER, Align.MIN))
        g = blk - cyl
        h = h + g
        h = h.solids()[0] if len(h.solids()) == 1 else h
        zs = fc[2] - np.sqrt((FE.OD / 2) ** 2 - (LEVER4_GRIP_W / 2) ** 2)
        print(f"lever 4 grip: square {LEVER4_GRIP_W:g} (across) x {LEVER4_GRIP_T:g} (along the ferrule) centred at {np.round(fc, 3).tolist()} (ferrule centre + {LEVER4_HOLDER_SHIFT:g} along the ferrule), "
              f"from the holder top z {z_top:.3f} up, cut by the ferrule surface (D {FE.OD:g}): bottom of the cut z {fc[2] - FE.OD / 2:.3f} at the middle, "
              f"{zs:.3f} at the sides; grip volume {g.volume:.3f}; joined: {len(h.solids())} solid(s)")
    pv = o + L4H.HEIGHT * t
    print(f"lever 4 holder: under {LEVER4_HOLDER_JOINT} {np.round(p, 3).tolist()} (back face {LEVER4_HOLDER_BACK:g} behind the ferrule centre), opening along {np.round(t, 4).tolist()} (toward F tube 1); "
          f"top face z {z_top:.3f} (ferrule bottom {LEVER4_HOLDER_DZ:+g}), groove centre z {zc:.3f} (model202611 {L4H.Z_ASSY:g}); "
          f"pivot (R{L4H.TOP_R:g} centre) ({pv[0]:.3f}, {pv[1]:.3f}); valid {h.is_valid}")
    return h


def _b_valve_ferrules():
    from build123d import Location, Plane, Vector

    sys.path.insert(0, str(ROOT / "cad/tubes/ocp"))
    sys.path.insert(0, str(ROOT / "cad/lever_base/ocp"))
    import lever_base as LB
    from ferrule import ferrule

    import ferrule as FE

    fs = {L: ferrule(L, beads=[FE.BEAD_OFFSET_BOTH, L - FE.BEAD_OFFSET_BOTH]) for L in {VALVE_FERRULE_L, *VALVE_FERRULE_L_BY.values()}}  # 飾り線は両側(L8 と同じ)
    out = {}
    js = valve_joints()
    for k, (p, t) in js.items():
        L = VALVE_FERRULE_L_BY.get(k, VALVE_FERRULE_L)
        out[f"ferrule_{k}"] = Location(Plane(origin=Vector(*(p - VALVE_FERRULE_OVER * t)), z_dir=Vector(*t))) * fs[L]
    LB.BAR_L = LEVER_BASE_BAR_L
    for k in LEVER_ON:
        out[f"lever_base_{k}"] = LB.placed(tuple(js[k][0]))
        if f"ferrule_{k}" in out:  # 桂を掴む部分を桂の形で切る(飾り線の分。2026-12-19 ユーザー指示「レバーベースの桂を掴む部分のカットを桂に合わせて」)
            b = out[f"lever_base_{k}"] - out[f"ferrule_{k}"]
            out[f"lever_base_{k}"] = b.solids()[0] if len(b.solids()) == 1 else b
    if SHOW_LEVERS:  # model202611 の valve12_ferrules.lever_parts の第 1〜3 の分(レバーホルダ・レバー・指板・鍵管)
        import lever_assy as LA
        import lever_holder as LH

        hloc = levers123_holder_location()
        out["lever_holder"] = hloc * LH.lever_holder()
        out.update(dict(LA.parts(hloc)))
    return out


def levers123_holder_location():
    """第 1〜3 のレバーホルダの Location(レバー支持台(LEVER_ON)の孔に合わせる)。第 1〜3 レバーの腕の上書き(LEVER_ARM)もここで当てる。"""
    sys.path.insert(0, str(ROOT / "cad/lever_base/ocp"))
    sys.path.insert(0, str(ROOT / "cad/lever_holder/ocp"))
    sys.path.insert(0, str(ROOT / "cad/lever/ocp"))
    import lever2 as LV
    import lever_base as LB
    import lever_holder as LH

    for k, v in LEVER_ARM.items():  # 第 1〜3 レバーの腕(cad/lever の lever2 を上書き)
        setattr(LV, k, v)
    LB.BAR_L = LEVER_BASE_BAR_L
    js = valve_joints()
    holes = sorted((LB.placed_hole(tuple(js[k][0])) for k in LEVER_ON), key=lambda h: h[0][0])
    seat = [c - LB.BAR_T / 2 * a for c, a in holes]  # 孔の中心、板の −Z の面の上
    print(f"lever holder: hole centres on the lever bases {[c.round(3).tolist() for c in seat]}")
    return LH.placed_location(seat[0], seat[1], -holes[0][1])


SHOW_LEVER_NUTS = True  # レバーの軸の先のナット(2026-12-19 ユーザー指示「1-3のレバーの軸芯の先にナットをつけます。…ホルダーの左右に1個ずつ配置」「第4の回軸のホルダの先-Z側に1弧配置」)
LEVER_NUT = ((6.0, 2.0), (8.0, 2.0), (6.0, 2.0))  # 軸の向きに並ぶ (直径, 幅): 幅 6、中央 2 が φ8、その左右に φ6 × 2
LEVER_NUT_HOLE = 3.0  # 軸の通る孔(ホルダの孔 φ3 と同じ。ねじは作らない)


def lever_nut():
    """レバーの軸のナット: 局所の +Z に LEVER_NUT の円筒を並べ(z = 0〜6)、φ LEVER_NUT_HOLE の孔。"""
    from build123d import Align, Cylinder, Pos

    a = (Align.CENTER, Align.CENTER, Align.MIN)
    z, nut = 0.0, None
    for d, w in LEVER_NUT:
        c = Pos(0, 0, z) * Cylinder(d / 2, w, align=a)
        nut = c if nut is None else nut + c
        z += w
    return nut - Cylinder(LEVER_NUT_HOLE / 2, z, align=a)


def _b_lever_nuts(holder4):
    """第 1〜3 のレバーホルダの軸(局所の X 軸、y = 0・z = TOP_R)の両端の外側に 1 個ずつ、第 4 のレバーホルダの軸(Z)の −Z の端の先に 1 個。"""
    import numpy as np
    from build123d import Align, Cylinder, Location, Plane, Pos

    sys.path.insert(0, str(ROOT / "cad/lever_holder/ocp"))
    import lever_holder as LH

    W = sum(w for _, w in LEVER_NUT)
    nut = lever_nut()
    hloc = levers123_holder_location()
    out = {"lever_nut_1": hloc * Location(Plane(origin=(-W, 0, LH.TOP_R), z_dir=(1, 0, 0))) * nut,
           "lever_nut_2": hloc * Location(Plane(origin=(LH.DEPTH, 0, LH.TOP_R), z_dir=(1, 0, 0))) * nut}
    px, py = lever4_pivot_xy()
    bb = holder4.bounding_box()
    near = holder4 & Pos(px, py, bb.min.Z - 1) * Cylinder(4.5, bb.size.Z + 2, align=(Align.CENTER, Align.CENTER, Align.MIN))
    z0 = near.bounding_box().min.Z
    out["lever4_nut"] = Pos(px, py, z0 - W) * nut
    for k, v in out.items():
        c = v.bounding_box().center()
        print(f"{k}: centre {np.round([c.X, c.Y, c.Z], 3).tolist()}, volume {v.volume:.3f}, valid {v.is_valid}")
    print(f"lever 4 holder axis ({px:.3f}, {py:.3f}), -Z end z {z0:.3f}")
    return out


SHOW_ROTORS123 = True  # 第 1〜3 のローターまわり(2026-12-18 ユーザー指示「1-3ローターを入れる。V1-3にvalve-capを足す。…ストッパと回転子」)
SHOW_LEVER123_LINKS = True  # 第 1〜3 レバーと回転子をつなぐベアリングと連絡棒(2026-12-18 ユーザー指示「1-3レバーに連絡棒とベアリング」)


REVOLVER123_EXTRA = 2.5  # 第 1〜3 の回転子を軸の先端の側(+Z)へ高くする量(第 4 と同じ変更、2026-12-19 ユーザー指示「回転子への変更指示は1-3のにも適用する」)
REVOLVER123_CBORE = (8.0, 2.5)  # 第 1〜3 の回転子の中央の円筒の、先端の側の端面からのザグリ(径、深さ。第 4 と同じ)


def revolver123_setup():
    """第 1〜3 の回転子の上端 Z1 を 202611 の値 + REVOLVER123_EXTRA にする(cad/rotor の revolver を a103 の中だけ書き換える。
    回転子側のベアリングの位置(bearing_on_valve2.location)も Z1 から決まるので、一緒に上がる)。何度呼んでも同じ。"""
    sys.path.insert(0, str(ROOT / "cad/rotor/ocp"))
    import revolver as RV

    if not hasattr(RV, "_Z1_202611"):
        RV._Z1_202611 = RV.Z1
    RV.Z1 = RV._Z1_202611 + REVOLVER123_EXTRA
    return RV


def _b_rotors123():
    """第 1〜3 植込のローター・中ブタ・バルブキャップ・回転子・ストッパーゴム 2 つ・ストッパー。model202611 と同じ部品・置き方
    (cad/rotor/ocp/rotor_assy.parts。第 1 は回転子・ストッパーを反転)。a103 の第 1〜3 植込は 202611 と同じ位置(valve_row.VALVES)。
    回転子だけ a103 で作り直す(revolver123_setup で高くし、ザグリ。rotor_assy のキャッシュは 202611 の形なので使わない)。"""
    from build123d import Align, Cylinder, Plane, Pos

    sys.path.insert(0, str(ROOT / "cad/rotor/ocp"))
    import rotor_assy as RA
    import valve_row as VR

    RV = revolver123_setup()
    rv = RV.revolver() - Pos(0, 0, RV.Z1 - REVOLVER123_CBORE[1]) * Cylinder(REVOLVER123_CBORE[0] / 2, REVOLVER123_CBORE[1] + 1, align=(Align.CENTER, Align.CENTER, Align.MIN))
    rv = rv.solids()[0] if len(rv.solids()) == 1 else rv
    out = {n: sh for n, sh, _ in RA.parts(["valve1", "valve2", "valve3"])}
    for v in ("valve1", "valve2", "valve3"):
        s = rv.mirror(Plane.YZ) if v in RA.MIRRORED else rv
        out[f"{v}_revolver"] = Pos(VR.VALVES[v], 0, 0) * s
    print(f"revolvers 1-3: Z {RV.Z0:g}..{RV.Z1:g} (+{REVOLVER123_EXTRA:g}), counterbore D {REVOLVER123_CBORE[0]:g} x {REVOLVER123_CBORE[1]:g}; valid {rv.is_valid}")
    return out


def _b_lever123_links():
    """第 1〜3 レバーと回転子をつなぐベアリング(玉・外輪+軸)と ⌀3 の連絡棒。model202611 と同じ作り(cad/lever_bearing/ocp/bearing_on_valve2.parts):
    回転子側の玉は足の上のボスに(location)、レバー側の玉はレバーの先端の突起の端面に。レバーの位置だけ a103 のレバーホルダ(levers123_holder_location)で置く。"""
    import numpy as np
    from build123d import Location, Plane, Vector

    sys.path.insert(0, str(ROOT / "cad/lever_bearing/ocp"))
    import bearing as BR
    import bearing_on_valve2 as BV
    import lever2 as L
    import lever_assy as LA

    revolver123_setup()  # 回転子側の玉の高さ(Z1 から)
    hloc = levers123_holder_location()
    out = {}
    for name, (slot, valve, h, side) in LA.LEVERS.items():
        h = L.BOSS_H if h is None else h
        lloc = LA.lever_location(hloc, slot)
        m = L.tip_centre()
        end = L.THICK + h if side > 0 else -h  # 突起の端面(レバーの単品の z)
        c = lloc * Location((m.X, m.Y, end + side * BR.BALL_H))
        o = lloc * Location((m.X, m.Y, end))
        n = (c.position - o.position).normalized()
        y = Vector(0, -1, 0)
        lb = Location(Plane(origin=c.position, x_dir=y.cross(n), z_dir=n))
        la = BV.location(valve)
        oa, ob, rod = BV._link_shapes(la, lb)
        a, b = np.array(list(la.position)), np.array(list(lb.position))
        print(f"{name} link: rotor-side ball {np.round(a, 3).tolist()}, lever-side ball {np.round(b, 3).tolist()}, A-B {np.linalg.norm(b - a):.3f}, "
              f"rod {np.linalg.norm(b - a) - 2 * BR.ROD_END:.3f}")
        out.update({f"{valve}_lever_bearing_ball": la * BR.bearing(), f"{valve}_lever_bearing_outer": oa,
                    f"{name}_bearing_ball": lb * BR.bearing(), f"{name}_bearing_outer": ob, f"{name}_link_rod": rod})
    return out


# 2026-12-17 ユーザー指示「1-3レバーの足(+Zに出る部分)を変更。その先にあるφ5の突起の軸線がY方向に-10となるように。そしてそこからの-Z方向の直線部分を20mmぐらいとって、
# C状のカーブはRをもっと小さく。F管1との干渉を避ける」: 腕の終点のずらし +10 → −10(突起の軸 y 67.51 → 47.51、z 70.3 は同じ)、先端の手前に −Z へ直線 20、
# その手前を C 字の 5 次ベジェ(付け根の直線 5 の先から)。最小曲げ半径 ≥ 10 で +Y への張り出しが最小(scratch fit_c.py): 半径 9.86・9.94(前は S 字で 18.96)、
# 張り出し y 83.46 → 75.05(F 管 1 の表面は x −21 で y 約 80.05、z 47)。半径 ≥ 12 なら 76.85、≥ 8 なら 72.83
# 2026-12-17 ユーザー指示「直線部から曲がり始める部分の曲率を少し小さくする。全体がS字に見えるように」「+Y側への張り出しを少なくする、のでも良い」: 7 次ベジェ(ARM_CTRL7)にして、
# 右へ曲がる所(先端の直線から曲がり始める側)の最小曲げ半径 ≥ 15、左へ ≥ 10 で張り出しが最小(scratch fit_c7.py): 半径 14.98・9.99、張り出し y 75.05 → 77.25。
# 5 次のままでは右へ曲がる所は 13 前後までしか緩められなかった(張り出し 75.5)
# 2026-12-17 ユーザー指示「先端のベアリング受けの軸の位置を+Yに5mm戻す」: ARM_SHIFT −10 → −5(突起の軸 y 47.51 → 52.51)、同じ条件で探し直し: 半径 15.00・10.00、張り出し y 75.55
# 2026-12-19 ユーザー指示「1-3レバーはedge59,58など細かく面が別れてしまっているので、曲がり形状を工夫して面分割が少なくなるようにする。今の形状をほぼ維持しつつ円弧と直線に」:
# ARM_ARCS = (11.5, 15): 7 次ベジェと同じ始点・終点・向きで、円弧 R11.5(左、130.1°)+ 直線 12.93 + 円弧 R15(右、50.1°)。ベジェとのずれは最大 0.743(R は 0.5 刻みで探した、scratch armfit.py)
LEVER_ARM = {"ARM_SHIFT": -5.0, "ARM_TOP_STRAIGHT": 20.0, "ARM_CTRL7": (7.955, 1.592, (20.021, 39.408), (-11.677, 7.116)), "ARM_ARCS": (11.5, 15.0), "ARM_DROP": 60.8188799 + 2.5}  # ARM_DROP: 回転子を 2.5 高くした分、先端の突起(レバー側の玉)も 2.5 上げる(2026-12-19)
# 側面(レバーの面を正面に見る向き)の形(2026-12-20 ユーザー指示「側面のデザインについてはa103のも今回のにあわせる」。model202611 で決めた形、cad/lever/worklog.md #55〜#65):
# 指板に沿う直線の支え部(厚さ 1.5、指板の端から 25、先端の +Z 側の角 C1)、支え部と腕の内側の円弧の角 R1、腕の幅 6 → 5(上の輪郭を 1 内側へ、
# 内側はそれを 5 オフセット)、中間の直線 10(先の円弧 R2 はそれから決まる。ARM_ARCS の 15 は使わない)
LEVER_ARM.update({"ROOT_SUPPORT": (1.5, 25.0, 1.0), "ROOT_SUPPORT_FILLET": 1.0, "ARM_NARROW": 1.0, "ARM_MID_LINE": 10.0})
# 足の先の突き出し ARM_SHIFT −5 → +10(model202611 と同じ。2026-12-20 ユーザー指示「+10に揃えて下さい。2.1mmは十分な隙間と判断します。」):
# 今の側面の形なら +10 でもレバー 3 と F 管 1 は 2.104 離れる(#117 で −10 にしたのは前の S 字の張り出しで当たったため)。突起の軸 y 52.514 → 67.514、
# 連絡棒は 15 長くなる。これで第 1〜3 レバーの形は model202611 と同じ(違いは支持台の板の長さによる位置と連絡棒の長さ)
LEVER_ARM["ARM_SHIFT"] = 10.0
# 第 1〜3 レバーの腕を model_horner と共通に(2026-12-20 ユーザー指示「これで 1-3 レバーは共通化できたでしょう?」): cad/lever の lever2.ARM_COMMON_123
# (先端から下ろした直線と付け根の直線の間を 7 次ベジェ。第 3 レバーと F 管 1 は概算 1.29、cad/model_horner/worklog.md #55)。上の値はそれまでの経緯
sys.path.insert(0, str(ROOT / "cad/lever/ocp"))
import lever2 as _LV2  # noqa: E402

LEVER_ARM = dict(_LV2.ARM_COMMON_123)
SHOW_LEVERS = True  # レバーホルダと第 1〜3 レバー(2026-12-17 ユーザー指示「レバーホルダーをセット。第1〜3レバーもセット」)。レバー支持台(LEVER_ON)の孔に合わせる


VALVE_SLIDES_FULL = True  # 外管だけでなく抜差組立(中管・桂・頭管・外管など、各 build の部品全部)。2026-12-17 ユーザー指示「第1〜3の抜差組立を配置。F,Bb両方。model202611共通です」
SHOW_VALVE_SLIDE_OUTERS = ("Bb1", "Bb2", "F1", "F2", "F3")  # 第 1〜3 の抜差の外管だけ(model202611 の cad/valves の各抜差と同じ。Bb3 は _b_v3_bb_slide で全部出す)。2026-12-17 ユーザー指示「第1から第3の外管をつけます」


def _b_valve_slide_outers():
    import importlib

    mods = {"Bb1": "valve1_bb1_slide", "Bb2": "valve2_bb2_slide", "F1": "valve1_f1_slide", "F2": "valve2_f2_slide", "F3": "valve3_f3_slide"}
    out = {}
    for tag in SHOW_VALVE_SLIDE_OUTERS:
        parts = importlib.import_module(mods[tag]).build()[0]
        out.update({f"{tag}_{k}": v for k, v in parts.items() if VALVE_SLIDES_FULL or k.startswith("outer_tube")})
    return out


SHOW_BODY_FERRULES = True  # 管体組立の桂(L8、飾り線は両側、幅の中央を継ぎ目に)。2026-12-17 ユーザー指示「F管3のA,Bの間に桂」「1番管と2番管の継ぎ目にも桂。これの径はそこでの径に合わせます」
BODY_FERRULE_L = 8


def sized_ferrule(d_tube: float, length: int = BODY_FERRULE_L):
    """内径 = 管の外径 d_tube、肉厚は標準の桂(cad/tubes の ferrule、外径 13.6 / 内径 12.8)と同じ 0.4 の桂。飾り線も同じ形・位置。"""
    sys.path.insert(0, str(ROOT / "cad/tubes/ocp"))
    import ferrule as F
    from build123d import Align, Cylinder

    keep = F.R
    F.R = d_tube / 2 + (F.OD - F.ID) / 2
    try:
        solid = Cylinder(F.R, length, align=(Align.CENTER, Align.CENTER, Align.MIN))
        for zc in F.VARIANTS[length]:
            solid = solid + F._bead(zc)
    finally:
        F.R = keep
    return solid - Cylinder(d_tube / 2, length, align=(Align.CENTER, Align.CENTER, Align.MIN))


def _body_joints():
    """桂の継ぎ目: 名前 → (点, 向き, 管の外径)。F 管 3A・3B の継ぎ目(x = F3_SPLIT_X)と、1番管・2番管の継ぎ目(1番管の細端)。"""
    import numpy as np
    import tubes as T
    from build123d import Box, Wire

    import bell03_surface as BS
    import bell_place as BP
    from make_mensur import X_END, diameter

    keep = T._tube, T._sweep_tube
    T._tube = lambda edges: (Box(1, 1, 1), Wire(edges))
    T._sweep_tube = lambda *a, **k: Box(1, 1, 1)
    try:
        es = list(T.f_tube_3()[1].edges())
    finally:
        T._tube, T._sweep_tube = keep
    k = next(i for i, e in enumerate(es) if e.geom_type.name == "LINE" and abs(e.position_at(1.0).X - T.F3_SPLIT_X) < 1e-6)
    joints = {"f3ab": (np.array(tuple(es[k].position_at(1.0))), np.array(tuple(es[k].tangent_at(1.0))), 12.8)}
    p, t = branch1_end()
    d = float(diameter(min(BS.centerline().length + branch1_wire().length, X_END))) + 2 * BP.WALL  # 1番管の細端の外径
    joints["branch12"] = (np.array(p), np.array(t), d)
    return joints


def _b_body_ferrules():
    """F 管 3A・3B の継ぎ目(x = F3_SPLIT_X)と、1番管・2番管の継ぎ目(1番管の細端)の桂。"""
    import numpy as np
    from build123d import Location, Plane, Vector

    joints = _body_joints()
    out = {}
    for name, (p, t, d) in joints.items():
        out[f"ferrule_{name}"] = Location(Plane(origin=Vector(*(p - BODY_FERRULE_L / 2 * t)), z_dir=Vector(*t))) * sized_ferrule(d)
        print(f"body ferrule {name}: at {np.round(p, 3).tolist()}, tube OD {d:.3f}")
    # ベルと 1番管の継ぎ目(2026-12-17 ユーザー指示「ベルと1番管の継ぎ目の桂も追加」): model202611 の ferrule_bell_branch1(L14、内径・外径とも
    # 管に合わせた直線テーパ、軸はベル平面の中)をそのまま、a103 のベルの置き方で。継ぎ目の前後 15 の芯線は bell03 と同じ(ずれ 6e-5)
    sys.path.insert(0, str(ROOT / "cad/model202611/body_assy/branch2/ocp"))
    import ferrule_bell_branch1 as FB

    fs, info = FB.parts(bell_matrix())
    out.update({"ferrule_bell_branch1": fs[0][1]})
    print(f"body ferrule bell_branch1: ID {info['ids'][0]:.3f} -> {info['ids'][1]:.3f}")
    return out


def _b_v3_bb_slide():
    import bb_slide as S
    import valve3_bb3_slide as V3
    from valve_row import VALVES

    bow, bow_len, j = S.trimmed_bow("b3bow", True)
    from build123d import Pos, Rot
    from inner_tube import inner_tube

    li = V3.L_TUBE - V3_BB_INNER_SHORT  # 中管の長さ(外管は V3.L_TUBE のときのまま)
    if V3_BB_SLIDE_PULL_CLEAR is None:  # ムダ管 + 隙間 + 中管の道のりは、中管 V3.L_TUBE のときと同じなので、抜き量も同じ
        d = S.solve_eq(S.required_extra(V3.CENTS_TOTAL) - S.required_extra(V3.CENTS_SLIDE2), bow_len, V3.L_TUBE)
    elif V3_BB_SLIDE_PULL_CLEAR == "in":  # 差し込んだ姿(2026-12-19 ユーザー指示「Bb第3抜差しも差し込んで」)
        d = 0.0
    else:  # d = 0 で中管の先端はつばの面から 中管 − 桂の中管側 だけ奥
        d = li - S.FER6 + V3_BB_SLIDE_PULL_CLEAR
    x_c = VALVES[V3.VALVE]
    parts, info = S.parts6(x_c, bow, j, V3.L_TUBE, d)
    if V3_BB_INNER_SHORT:
        for nm, dx in (("L", -S.PITCH / 2), ("R", +S.PITCH / 2)):
            parts[f"inner_tube_{nm}"] = Pos(x_c + dx, info["y_b"], S.Z_B) * Rot(-90, 0, 0) * inner_tube(li)
            # ムダ管: 中管と同じ径、長さ V3_BB_INNER_SHORT。外管の奥(枝管側)で、枝管の出口の端面に突き当てる
            parts[f"dummy_tube_{nm}"] = Pos(x_c + dx, S.Y_STUB - V3_BB_INNER_SHORT, S.Z_B) * Rot(-90, 0, 0) * inner_tube(V3_BB_INNER_SHORT)
    print(f"valve 3 B♭ slide: inner {li:g}, dummy {V3_BB_INNER_SHORT:g}, outer {info['outer_len']:g} (collar y {info['y_c']:.3f}), pulled d {d:.3f}")
    return parts


def _b_slides():
    import slides

    return dict(slides.inner_tubes() + slides.bows() + slides.outer_ferrules())


SHOW_MOUTHPIPE_ASSY = True  # 吹込管組立(2026-12-17 ユーザー指示「吹込み管組立のレベルで、補強管、吹込み桂、吹込み補強板を配置」「水抜きも表示する」)
SHOW_MOUTHPIECE = True  # マウスピース D176L28T45 を吹込管の入口に(2026-12-19 ユーザー指示)
SHOW_MOUTHPIPE_STAY = True  # 吹込管(補強管)とベルの間の支柱(2026-12-17 ユーザー指示)


class _mp202611_path(_model202611_path):
    """model202611 の吹込管の部品(body_assy/mouthpipe/ocp: mouthpipe_sleeve・mouthpipe_plate・mouthpipe_stay)を借りる間のパス。"""

    def __enter__(self):
        super().__enter__()
        sys.path.insert(0, str(ROOT / "cad/model202611"))
        import model_paths

        model_paths.add()
        sys.path.insert(0, str(ROOT / "cad/model202611/body_assy/mouthpipe/ocp"))
        return self


def _b_mouthpipe_sleeve(w):
    """補強管と吹込桂: model202611 の mouthpipe_sleeve.hook と同じ形(入口 M から入口の直線に沿って SLEEVE_L、内径 = 吹込管の外径、
    桂は外径 RCV_OD・長さ RCV_L に V 溝)を、a103 の芯線 w(太い端 → 入口)の入口に置く。"""
    from build123d import Axis, Location, Plane, Polyline, Vector, make_face, revolve

    with _mp202611_path():
        import ferrule as FE
        import mouthpipe_sleeve as MS

        d0, d1, _, _ = MS.sleeve_dims()
        SL, SW, RO, RL = MS.SLEEVE_L, MS.SLEEVE_WALL, MS.RCV_OD, MS.RCV_L
        zb, bw, bh = FE.BEAD_OFFSET, FE.BEAD_W / 2, FE.BEAD_H
    if w.edges()[-1].length < SL:
        raise ValueError(f"entry straight {w.edges()[-1].length:.3f} is shorter than the sleeve {SL}")
    q, t = w.position_at(1.0), w.tangent_at(1.0)
    t = Vector(t.X, t.Y, t.Z).normalized()
    loc = Location(Plane(origin=Vector(q), z_dir=-t))
    sleeve = loc * revolve(make_face(Polyline((d0 / 2, 0, 0), (d1 / 2, 0, SL), (d1 / 2 + SW, 0, SL), (d0 / 2 + SW, 0, 0), close=True)), axis=Axis.Z)
    ro = lambda z: (d0 + (d1 - d0) * z / SL) / 2 + SW  # noqa: E731  補強管の外半径
    R = RO / 2
    rsec = Polyline((ro(0), 0, 0), (R, 0, 0), (R, 0, zb - bw), (R - bh, 0, zb), (R, 0, zb + bw), (R, 0, RL), (ro(RL), 0, RL), close=True)
    rcv = loc * revolve(make_face(rsec), axis=Axis.Z)
    print(f"mouthpipe sleeve: entry {[round(v, 3) for v in q]}, L {SL:g}, ID {d0:.3f} -> {d1:.3f}, wall {SW:g}; valid {sleeve.is_valid}; "
          f"receiver ferrule OD {RO:g} L {RL:g}, valid {rcv.is_valid}")
    return {"mouthpipe_sleeve": sleeve, "mouthpipe_receiver_ferrule": rcv}


MP_PLATE_THICK_EXT = 10.0  # 補強板の太端側の末端を、model202611 の位置から芯線に沿って太端の側へ延ばす長さ(2026-12-17 ユーザー指示)


def _outer_shell(tube, w, t):
    """管 tube(壁の立体)の外面を、外へ t 厚くした殻。内面は管の外面そのもの。外面の判定: 面の点から立体の外向きの法線に沿って
    進んだとき、管の壁にもう一度入らない面(内面なら穴を渡って向かいの壁に入る)。端面(法線が芯線の向き)は、厚くしたものが壁と重なるので除く。"""
    import numpy as np
    from build123d import GeomType, Solid

    sols = tube.solids()
    inside = lambda q: any(x.is_inside(tuple(q)) for x in sols)  # noqa: E731
    out = None
    for f in tube.faces():
        if f.geom_type == GeomType.PLANE:  # 端面・辺ごとの立体のつなぎ目の輪(外面は平面でない)
            continue
        c = np.array(tuple(f.position_at(0.5, 0.5)))  # 面の上の点(面の中心は 1 周の面だと軸の上に来る)
        n = np.array(tuple(f.normal_at(0.5, 0.5)))
        if inside(c + 0.1 * n):  # 法線が立体の中を向く(向きが逆の面): 反対に
            n = -n
        if any(inside(c + k * n) for k in np.arange(0.3, 20.0, 0.15)):  # 内面
            continue
        sh = Solid.thicken(f, t)
        if not sh.is_inside(tuple(c + 0.5 * t * n)):  # 内へ厚くなった
            sh = Solid.thicken(f, -t)
        out = sh if out is None else out + sh
    return out


def _b_mouthpipe_plate(w, tube=None):
    """吹込補強板: model202611 の mouthpipe_plate.hook と同じ作り方(吹込管の外面に厚み PLATE_T の半割り、吹込管平面の +Z 側、
    太い端は BEVEL_DEG の斜めカット)。範囲(2026-12-17 ユーザー指示):
    - 太い端の側: 芯線に沿った太い端からの長さを model202611 と同じに(s0 = 円弧 B の終わり + START_FROM_B)、そこから太端の側へ MP_PLATE_THICK_EXT 延ばす。
    - 細い端の側: 植込との相対位置を model202611 と同じに = 端の点の x を model202611 の板の細い端の x と同じに(第 1〜3 植込の x が同じなので)。"""
    import mouthpipe
    import numpy as np
    from build123d import Compound, Keep, Plane, Vector, Wire, import_brep, split
    from scipy.optimize import brentq

    from claude_cad.vss import variable_pipe_law

    with _mp202611_path():
        import mouthpipe_plate as MPL
        import mouthpipe_try as MT

        sub_edges, PT, SB, EF, NS, BV = MPL.sub_edges, MPL.PLATE_T, MPL.START_FROM_B, MPL.END_PAST_FOLLOW, MPL.N_SEC, MPL.BEVEL_DEG
        bore, WALL = MT.bore, MT.WALL_MP
    w0 = import_brep(str(mouthpipe.SRC / "mouthpipe202611_centerline.brep"))
    w0 = Wire(w0.edges()) if not isinstance(w0, Wire) else w0
    L0 = [e.length for e in w0.edges()]  # thick, join1, guide(円弧 B), join2, follow, entry
    s0 = sum(L0[:3]) + SB - MP_PLATE_THICK_EXT
    x1 = w0.position_at((sum(L0[:5]) + EF) / w0.length).X
    Ltot = w.length
    s1 = brentq(lambda s: w.position_at(s / Ltot).X - x1, s0, Ltot, xtol=1e-9)
    P = np.array([[v.X, v.Y, v.Z] for v in w.vertices()])
    nrm = np.linalg.svd(P - P.mean(axis=0))[2][2]
    nrm = nrm if nrm[2] > 0 else -nrm
    org = P.mean(axis=0)
    walls = []
    for sa, e in sub_edges(w, s0, s1):
        ss = np.linspace(0.0, e.length, NS)
        od = bore(Ltot - (sa + ss)) + 2 * WALL
        kw = {} if e.geom_type.name == "LINE" else {"binormal": tuple(float(x) for x in nrm)}
        # tube を渡すと、ここは範囲の型だけ(内外に 0.5 の余裕): 板そのものは吹込管の外面を PT 厚くした殻(下の _outer_shell)
        m = 0.5 if tube is not None else 0.0
        inner, _ = variable_pipe_law(Wire([e]), ss, od - 2 * m, solid=True, **kw)
        outer, _ = variable_pipe_law(Wire([e]), ss, od + 2 * PT + 2 * m, solid=True, **kw)
        walls += list(split(outer - inner, bisect_by=Plane(origin=Vector(*org), z_dir=Vector(*nrm)), keep=Keep.TOP).solids())
    q0v, t0v = w.position_at(s0 / Ltot), w.tangent_at(s0 / Ltot)
    t0 = np.array([t0v.X, t0v.Y, t0v.Z]) / t0v.length
    t0 = t0 - (t0 @ nrm) * nrm
    t0 /= np.linalg.norm(t0)
    A = np.array([q0v.X, q0v.Y, q0v.Z]) + (float(bore(Ltot - s0)) / 2 + WALL) * nrm
    th = np.deg2rad(BV)
    pn = np.cross(np.cross(t0, nrm), np.cos(th) * t0 - np.sin(th) * nrm)
    if pn @ (30.0 * t0) < 0:
        pn = -pn
    plate = Compound([x for s in walls for x in split(s, bisect_by=Plane(origin=Vector(*A), z_dir=Vector(*pn)), keep=Keep.TOP).solids()])
    if tube is not None:  # 2026-12-19 ユーザー指示「補強板は境界で切り取った吹込み管外面サーフェスを板厚分オフセットして形成すれば干渉するはずがない」
        plate = Compound((_outer_shell(tube, w, PT) & plate).solids())
    q1 = w.position_at(s1 / Ltot)
    print(f"mouthpipe plate: centerline {s0:.3f} -> {s1:.3f} from the thick end (model202611 thick-side length {s0 + MP_PLATE_THICK_EXT:.3f} - {MP_PLATE_THICK_EXT:g}; thin end x {x1:.3f} = model202611), "
          f"ends {np.round(list(q0v), 3).tolist()} -> {np.round(list(q1), 3).tolist()}; t {PT:g}, bevel {BV:g} deg; "
          f"{len(plate.solids())} solids, valid {plate.is_valid}, volume {plate.volume:.2f}")
    return plate


def _b_mouthpipe_stay(M, d, bell):
    """吹込管(補強管)とベルの間の支柱: model202611 の mouthpipe_stay.build をそのまま(ベルの faces_4 とベル芯線の平面の交線、
    補強管の外面の母線、その間の U 字、直径 4 の掃引、両端の斜めカット)。d は補強管・吹込桂・吹込管・芯線。"""
    with _mp202611_path():
        import mouthpipe_stay as MSt

        stay, path = MSt.build(M, d, bell)
    return stay


def _b_water_key():
    """水抜き(cad/model_a103/mouthpipe_assy/ocp/mouthpipe_assy.py の部品)を、単独の姿勢(芯線の平面 z = 0)から組立へ戻す。
    吹込管の壁は、水抜きの穴をあけたものに置き換える。"""
    sys.path.insert(0, str(HERE.parent / "mouthpipe_assy/ocp"))
    import mouthpipe_assy as MA

    parts, _ = MA.assembly()
    back = MA.POSE.inverse()
    return {k: back * v for k, v in parts if k != "mouthpipe_centerline"}


SHOW_ENTRY_RIM_LINE = False  # 吹込管の入口とベルの縁を結ぶ補助線(赤)。2026-12-14 ユーザー指示で消す


def _b_mouthpipe_centerline():
    import mouthpipe

    return mouthpipe.centerline()[0]


def _b_mouthpiece(w):
    """マウスピース D176L28T45(cad/mouthpiece)を吹込管の入口に差し込む(2026-12-19 ユーザー指示「マウスピースを組み込む」)。
    model202611 の mouthpiece_place.hook と同じ置き方: 軸(リム → 出口、ローカル +Z)は入口の芯線の向きの逆、差込 INSERT_L 18 で
    ローカルの z = MP_LEN − INSERT_L が入口の面に来る(シャンクの外径はそこで吹込管の入口の内径と同じ)。"""
    from build123d import Location, Plane, Vector

    sys.path.insert(0, str(ROOT / "cad/mouthpiece/ocp"))
    import D176L28T45 as MPC

    with _mp202611_path():
        import mouthpipe_try as MT
    if abs(MPC.INSERT_L - MT.SHANK_LEN) > 1e-9 or abs(MPC.RECEIVER_D - MT.SHANK_IN) > 1e-9 or abs(MPC.SHANK_TAPER - MT.SHANK_TAPER) > 1e-9:
        raise ValueError("mouthpiece shank and mouthpipe receiver disagree (INSERT_L / RECEIVER_D / SHANK_TAPER)")
    q, t = w.position_at(1.0), w.tangent_at(1.0)
    t = Vector(t.X, t.Y, t.Z).normalized()
    z_in = MPC.C.MP_LEN - MPC.INSERT_L
    origin = Vector(q) + t * z_in  # リムの端面の中心
    solid, *_ = MPC.build()
    mp = Location(Plane(origin=origin, z_dir=-t)) * solid
    print(f"mouthpiece {MPC.NAME}: entry {[round(v, 3) for v in q]}, rim centre {[round(v, 3) for v in origin]}, "
          f"axis (rim -> exit) {[round(-v, 5) for v in t]}, insert {MPC.INSERT_L:g}, protrudes {z_in:g}; valid {mp.is_valid}, volume {mp.volume:.1f}")
    return mp


def _b_mouthpipe_tube():
    import mouthpipe

    return mouthpipe.tube()


def _b_f3_parts():
    import tubes

    return tubes.f_tube_3_parts()


def _b_f3_centerline():
    import tubes

    return tubes.f_tube_3()[1]


FBR_T_SEAT_KEY = 0.7  # キャッシュの鍵(座の厚さ f_slide_braces.T_SEAT)
SHOW_FINGER_HOOKS = True  # F・B♭ 第 2 抜差の引手環(指掛け座・棒・リング、model202611 と共通)
SHOW_VALVE_BRACES = True  # 植込まわりの支柱(2026-12-19 ユーザー指示「植込周りに支柱。外管同士や1−3抜差組立の支柱は202611と同じ」)
SHOW_BRANCH2_BELL_BRACE = True
SHOW_MORE_BRACES = True  # 吹込管とベル・1番管と B♭ 第 3 の外管・吹込管と B♭ 第 1 の外管の支柱(2026-12-19)  # 2番管とベルの支柱(2026-12-19 ユーザー指示「2番管とベルの近接位置にも支柱。座の回転はない方が良い。つまり平面対称」)
# model202611 の f_slide_braces.BACK_TO_BACK_CYL・BOW_SELF の名前 → a103 の部品名(B♭ 第 3 の抜差は a103 の _b_v3_bb_slide。外管・頭管は 202611 と同じ)
BRACE_NAME_A103 = {"Bb3_outer_tube_L": "v3_bb_slide_outer_tube_L", "Bb3_outer_tube_R": "v3_bb_slide_outer_tube_R",
                   "Bb3_ferrule_L": "v3_bb_slide_ferrule_L", "Bb3_ferrule_R": "v3_bb_slide_ferrule_R", "Bb3_bow": "v3_bb_slide_bow"}
BRACES_SKIP = ("brace_st_l34_bb1",)  # 202611 の bb34 の桂(a103 にはない)とつなぐもの


def _fbr():
    sys.path.insert(0, str(ROOT / "cad/model202611/body_assy/f_slide/ocp"))
    sys.path.insert(0, str(ROOT / "cad/braces/ocp"))
    import f_slide_braces as FBR

    return FBR


BOW_BOTTOM_BRACES = ("brace_f3_bow", "brace_bb3_bow")  # 頭管の内側 R の底に置く支柱(2026-12-19 ユーザー指示「F第3抜差の頭の形状と支柱について、2本が並走する内側Rの中心に支柱位置を合わせられるように…」)


def bow_bottom_brace(name, w):
    """頭管の芯線 w の、内側 R の底(接線が X 方向)の支柱。202611 の bow_self_brace と同じ座・芯で、位置だけ底に固定する:
    芯線に沿って BOW_SEP より離れた 2 点が一番近づく所の 2 本の枝のうち、曲率の大きい方(内側 R)の上で接線の Y 成分が 0 の点 A、
    相手の枝の上で A に一番近い点 B(B での接線に直交)。"""
    import numpy as np
    from scipy.optimize import brentq, minimize_scalar

    FBR = _fbr()
    from brace_core import L_MIN, brace_core
    from brace_plate_wrap import seat_on_cylinder
    from build123d import Location, Plane

    r, t = FBR.BOW_R, FBR.T_SEAT
    L = w.length
    s = np.linspace(0.0, 1.0, 1601)
    P = np.array([tuple(w @ q) for q in s])
    D = np.linalg.norm(P[:, None, :] - P[None, :, :], axis=2)
    D[np.abs(s[:, None] - s[None, :]) * L < FBR.BOW_SEP] = np.inf
    i, k = np.unravel_index(int(np.argmin(D)), D.shape)
    h = 25.0 / L  # 底を探す範囲(芯線に沿って ±25)
    curv = lambda q: float(np.linalg.norm(np.cross(np.array(tuple(w % (q + 1e-4))), np.array(tuple(w % (q - 1e-4))))) / (2e-4 * L))  # noqa: E731
    ia, ib = (s[i], s[k]) if curv(s[i]) > curv(s[k]) else (s[k], s[i])
    ty = lambda q: float(np.array(tuple(w % q))[1])  # noqa: E731
    qs = np.linspace(max(0.0, ia - h), min(1.0, ia + h), 401)
    v = [ty(q) for q in qs]
    roots = [brentq(ty, qs[j], qs[j + 1], xtol=1e-14) for j in range(len(qs) - 1) if v[j] * v[j + 1] < 0]
    assert roots, f"{name}: 内側の枝で接線が X 方向の点がない"
    sa = min(roots, key=lambda q: abs(q - ia))
    A = np.array(tuple(w @ sa))
    sb = minimize_scalar(lambda q: float(np.linalg.norm(np.array(tuple(w @ q)) - A)), bounds=(max(0.0, ib - h), min(1.0, ib + h)),
                         method="bounded", options=dict(xatol=1e-12)).x
    B_ = np.array(tuple(w @ sb))
    Ta, Tb = (np.array(tuple(w % q)) for q in (sa, sb))
    Ta, Tb = Ta / np.linalg.norm(Ta), Tb / np.linalg.norm(Tb)
    n = (B_ - A) / np.linalg.norm(B_ - A)
    gap = float(np.linalg.norm(B_ - A) - 2 * r)
    # 支柱の長さ(座 t × 2 + 芯 L_MIN)は変えない。外側の枝(B)の座は、広げた分(gap − 2t − L_MIN)だけ管から浮かせる(2026-12-19 ユーザー指示:
    # 座の両端が管に接し、中央に隙間。B の相手に向いた面は管軸の向きに凹んでいて、幅 W の座の両端が e = Rs − √(Rs² − (W/2)²) 食い込むため)
    import brace_plate_blank as BPB

    lift = gap - 2 * t - L_MIN
    assert lift > -0.01, f"{name}: 外面の間 {gap:.4f} で芯が最小 {L_MIN} に足りない"
    lift = max(lift, 0.0)
    Rs = 1 / max(curv(sb), 1e-9) - r
    e = Rs - math.sqrt(Rs * Rs - (BPB.WIDTH / 2) ** 2)
    seats = []
    for C, T, d, rr in ((A, Ta, n, r), (B_, Tb, -n, r + lift)):
        x = d - (d @ T) * T
        seat, _ = seat_on_cylinder(rr, 0.0, 0.0, t)
        seats.append(Location(Plane(origin=tuple(C), x_dir=tuple(x / np.linalg.norm(x)), z_dir=tuple(T))) * seat)
    core = Location(Plane(origin=tuple(A + (r + t) * n), x_dir=tuple(Ta), z_dir=tuple(n))) * brace_core(L_MIN)
    print(f"{name}: B seat lifted {lift:.4f} off the tube (needed e {e:.4f} for the seat ends on the concave side, surface R {Rs:.2f}); core {L_MIN:g}, seats {t:g}")
    print(f"{name}: inner-R bottom A {np.round(A, 3).tolist()} (curvature R {1 / curv(sa):.2f}, tangent {np.round(Ta, 5).tolist()}), "
          f"B {np.round(B_, 3).tolist()} (R {1 / max(curv(sb), 1e-9):.2f}), gap {gap:.3f} (closest elsewhere {D[i, k] - 2 * r:.3f}), "
          f"axis to tangents {np.degrees(np.arccos(abs(n @ Ta))):.3f} / {np.degrees(np.arccos(abs(n @ Tb))):.3f} deg")
    return [(f"{name}_seat_a", seats[0]), (f"{name}_seat_b", seats[1]), (f"{name}_core", core)]


def _b_valve_braces(shapes):
    """第 1〜3 の抜差の外管どうし・抜差組立の 2 つの桂・頭管の中の支柱。model202611 と同じ表と作り(f_slide_braces の
    BACK_TO_BACK_CYL・BOW_SELF、back_to_back_cyl・bow_self_brace)を、a103 の部品(BRACE_NAME_A103 で名前を読み替え)で作る。
    頭管の芯線は 202611 の抜差のモジュールから取り、a103 の頭管と bbox の中心がずれていれば平行移動する。"""
    import numpy as np
    from build123d import Pos, Wire

    FBR = _fbr()
    sh = lambda k: shapes[BRACE_NAME_A103.get(k, k)]  # noqa: E731
    out = []
    for name, (a, b, *pl) in FBR.BACK_TO_BACK_CYL.items():
        if name in BRACES_SKIP:
            continue
        ra, rb = FBR.radius_of(a), FBR.radius_of(b)
        y = None
        if pl:
            kind, dist = pl[0]
            bb = sh(a).bounding_box()
            y = float(bb.min.Y + dist) if kind == "ring" else float(bb.max.Y - dist)
        ps, info = FBR.back_to_back_cyl(name, sh(a), ra, sh(b), rb, y, "core" in pl)
        out += ps
        print(f"{name}: gap {info['gap']:.3f}, seat t {info['t']:g}" + (f", core {info['core_len']:.3f}" if "core_len" in info else ""))
    for name, (bow, mod) in FBR.BOW_SELF.items():
        w = FBR.bow_centerline(mod)
        dv = sh(bow).bounding_box().center() - w.bounding_box().center()
        if dv.length > 1e-3:
            w = Wire((Pos(dv.X, dv.Y, dv.Z) * w).edges())
        if name in BOW_BOTTOM_BRACES:
            out += bow_bottom_brace(name, w)
            continue
        ps, info = FBR.bow_self_brace(name, w)
        out += ps
        print(f"{name}: bow centreline shifted {np.round([dv.X, dv.Y, dv.Z], 3).tolist()}; " + ", ".join(f"{k} {v:.3f}" for k, v in info.items() if k in ("gap", "core_len")))
    return dict(out)


MP_BELL_SEAT_A_LEN = 12.0  # 吹込管–ベルの支柱の吹込管側の座: 標準のブランク(長さ 18)を相似に縮めて 12(2026-12-19 ユーザー指示: 補強板との重なりを避ける)
BRACE_CORE_MIN = 2.0  # 管とベル・管と外管の支柱: 芯の長さがこれ未満なら芯なし(座 2 枚の背合わせ)。brace_core の下限 L_MIN 2.0


def _nearest(cl, other):
    """芯線 cl(Wire または Edge の並び)と形 other の最近接: (C(芯線の点), T(C での接線), Q(other の点))。支柱の位置を決める(ユーザー指示)。"""
    import numpy as np
    from build123d import Vertex, Wire
    from OCP.BRepExtrema import BRepExtrema_DistShapeShape

    w = cl if isinstance(cl, Wire) else Wire(list(cl))
    d = BRepExtrema_DistShapeShape(w.wrapped, other.wrapped)
    d.Perform()
    p, q = d.PointOnShape1(1), d.PointOnShape2(1)
    C, Q = np.array([p.X(), p.Y(), p.Z()]), np.array([q.X(), q.Y(), q.Z()])
    e = min(w.edges(), key=lambda x: x.distance_to(Vertex(*C)))
    ts = np.linspace(0.0, 1.0, 4001)
    s0 = ts[int(np.argmin([(e @ s - Vertex(*C).center()).length for s in ts]))]
    s0 = min(np.linspace(max(0.0, s0 - 1 / 4000), min(1.0, s0 + 1 / 4000), 2001), key=lambda s: (e @ s - Vertex(*C).center()).length)
    T = np.array(tuple(e % s0))
    return C, T / np.linalg.norm(T), Q


def _plane_x_point(cl, x, bell, near=None):
    """芯線 cl と平面 x の交点 C(near があれば near に一番近いもの、なければベルに近い方)、C での接線 T、C からベルの壁への垂線の足 Q。"""
    import numpy as np
    from build123d import Plane, Vertex
    from OCP.BRepExtrema import BRepExtrema_DistShapeShape

    hit = cl.intersect(Plane(origin=(x, 0, 0), z_dir=(1, 0, 0))).vertices()
    assert hit, f"芯線と平面 x {x} の交点がない"
    v = min(hit, key=lambda h: h.distance_to(bell)) if near is None else min(hit, key=lambda h: float(np.linalg.norm(np.array(tuple(h)) - near)))
    C = np.array(tuple(v))
    e = min(cl.edges(), key=lambda q: q.distance_to(v))
    ts = np.linspace(0.0, 1.0, 4001)
    s0 = ts[int(np.argmin([(e @ t - v.center()).length for t in ts]))]
    s0 = min(np.linspace(max(0.0, s0 - 1 / 4000), min(1.0, s0 + 1 / 4000), 2001), key=lambda t: (e @ t - v.center()).length)
    T = np.array(tuple(e % s0))
    d = BRepExtrema_DistShapeShape(Vertex(*C).wrapped, bell.wrapped)
    d.Perform()
    q = d.PointOnShape2(1)
    return C, T / np.linalg.norm(T), np.array([q.X(), q.Y(), q.Z()])


def _tube_bell_brace_sym(name, cl, tube, bell, x=None, near=None, seat_a_len=None):
    """管とベルの支柱(2026-12-19): 管の芯線とベルの壁の最短距離の 2 点 C・Q(支柱の位置を決める最近接点、ユーザー指示)、芯の軸 n = (Q − C)/|Q − C|。
    座は平面対称(座の回転なし、ユーザー指示): 2 枚とも長手を side = T × n(管の周方向)にそろえる(202611 の back_to_back と同じ向き。
    tube_bell_brace のベル側はベルの周方向で、2 枚がねじれる)。管の側は局所の円筒(半径はその場の断面から)に seat_on_cylinder、
    ベルの側は wrap の輪郭でベルの外面を厚くした殻を切り抜く。間が 2·T_SEAT + BRACE_CORE_MIN 以上なら芯(brace_core)、なければ座 2 枚で間を埋める。"""
    import numpy as np
    from build123d import Location, Plane, Solid, Vertex

    from claude_cad.surface_map import SeatParams, make_seat

    FBR = _fbr()
    from brace_core import brace_core
    from brace_plate_blank import blank_face
    from brace_plate_wrap import seat_on_cylinder

    if x is None:
        C, T, Q = _nearest(cl, bell)
    else:  # 平面 x と芯線の交点 C から、ベルの壁への垂線の足 Q(芯の軸はベルの面の法線)
        C, T, Q = _plane_x_point(cl, x, bell, near)
    n = (Q - C) / np.linalg.norm(Q - C)
    r = FBR.local_outer_r(tube, C, T)
    gap = float(np.linalg.norm(Q - C) - r)
    core = gap - 2 * FBR.T_SEAT >= BRACE_CORE_MIN
    t = FBR.T_SEAT if core else gap / 2
    side = np.cross(T, n)
    side /= np.linalg.norm(side)
    nx = n - (n @ T) * T
    if seat_a_len is None:
        seat_a, _ = seat_on_cylinder(r, 0.0, 0.0, t)
    else:  # 管の側の座のブランクを相似に縮める(長さ CHORD 18 → seat_a_len、幅も同じ比)
        import brace_plate_blank as BPB

        k = seat_a_len / BPB.CHORD
        seat_a, _ = seat_on_cylinder(r, 0.0, 0.0, t, BPB.blank_face(chord=seat_a_len, width=BPB.WIDTH * k, corner_r=BPB.CORNER_R * k))
    seat_a = Location(Plane(origin=tuple(C), x_dir=tuple(nx / np.linalg.norm(nx)), z_dir=tuple(T))) * seat_a
    face = min(bell.faces(), key=lambda f: f.distance_to(Vertex(*Q)))
    cutter = None
    for outward in (True, False):
        sol, _ = make_seat(face, blank_face(), SeatParams(point=tuple(Q), x_dir=tuple(side), thickness=FBR.CUT_T, mode="wrap", outward=outward, long_axis="x"))
        sol = sol if not isinstance(sol, list) else sol[0]
        cutter = sol if cutter is None else cutter + sol
    nq = np.array(tuple(face.normal_at(Vertex(*Q).center())))
    sgn = 1.0 if (nq @ -n) > 0 else -1.0
    seat_b = Solid.thicken(face, sgn * t) & cutter
    seat_b = seat_b.solids()[0] if len(seat_b.solids()) == 1 else seat_b
    out = {f"{name}_seat_a": seat_a, f"{name}_seat_b": seat_b}
    if core:
        out[f"{name}_core"] = Location(Plane(origin=tuple(C + (r + t) * n), x_dir=tuple(T), z_dir=tuple(n))) * brace_core(gap - 2 * t)
    print(f"{name}: C {np.round(C, 3).tolist()} (tube centreline), Q {np.round(Q, 3).tolist()} (bell), tube r {r:.3f}, gap {gap:.3f}, "
          f"axis {np.round(n, 4).tolist()} ({np.degrees(np.arccos(abs(n @ T))):.2f} deg to the tube), seats t {t:.3f} both long along {np.round(side, 4).tolist()}"
          + (f", core {gap - 2 * t:.3f}" if core else ", no core (back to back)"))
    return out


def _b_branch2_bell_brace(tube, bell):
    """2番管とベルの支柱(2026-12-19 ユーザー指示「2番管とベルの近接位置にも支柱。座の回転はない方が良い。つまり平面対称」)。"""
    import tubes

    return _tube_bell_brace_sym("brace_branch2_bell", tubes.branch2_centerline(), tube, bell)


def _b_mouthpipe_bell_brace(cl, tube, bell):
    """吹込管とベルの支柱(2026-12-19 ユーザー指示「吹込み管とベルの近接位置にも支柱」)。作りは 2番管とベルと同じ(平面対称)。"""
    return _tube_bell_brace_sym("brace_mouthpipe_bell", cl, tube, bell, seat_a_len=MP_BELL_SEAT_A_LEN)


F1_BELL_BRACE_X = 0.0  # F管1とベルの支柱の平面 x(2026-12-19 ユーザー指示「F管1とベルの間にも支柱。x=0の位置近辺」)


def _b_f1_bell_brace(tube, bell):
    """F管1(v4_to_v3_f)とベルの支柱(2026-12-19): 平面 x = F1_BELL_BRACE_X の芯線の点から、ベルへの垂線。座は平面対称。"""
    import tubes

    return _tube_bell_brace_sym("brace_f1_bell", tubes.v4_to_v3_f()[1], tube, bell, x=F1_BELL_BRACE_X)


def _b_f4_bell_brace(tube, bell):
    """F管4(tubes.f_tube_2)とベルの支柱(2026-12-19 ユーザー指示「F管4とべるの間にも支柱。ベル芯線のオフセット平面内の区間の丁度中間辺りで」):
    ベル平面のオフセット平面の上の円弧(芯線の 3 番目の辺)の中点 C から、ベルへの垂線。座は平面対称。"""
    import numpy as np

    import tubes

    w = tubes.f_tube_2()[1]
    arc = w.edges()[2]
    assert arc.geom_type.name == "CIRCLE", arc.geom_type
    C = np.array(tuple(arc @ 0.5))
    print(f"F tube 4 in-plane arc: length {arc.length:.3f}, mid point {np.round(C, 3).tolist()}")
    return _tube_bell_brace_sym("brace_f4_bell", w, tube, bell, x=float(C[0]), near=C)


def bell_inner_center():
    """ベルの曲げ内側の円の中心(ワールド)。tubes.f_tube_2 と同じ: make_centerline.geometry の c を bell_matrix で置く。"""
    import numpy as np
    from make_centerline import geometry

    M = bell_matrix()
    c = np.array(geometry(rot_z=BELL_ROT_Z)["c"], float)
    return M[:3, :3] @ np.r_[c, 0.0][:3] + M[:3, 3]


def _b_fslide2_branch1_brace(outer, branch1):
    """F管4 につく F管抜差の外管(f_slide_outer_tube_2)と 1番管の支柱(2026-12-19 ユーザー指示「F管4についているF管外管と1番管の間にも支柱。
    X位置はベル内円の中心に揃える」): 平面 x = ベルの曲げ内側の円の中心の x の上で、202611 の管どうしの支柱(f_slide_braces.brace)と同じ作り。"""
    import numpy as np
    from build123d import Solid, Vertex

    from claude_cad.surface_map import SeatParams, make_seat

    FBR = _fbr()
    from brace_plate_blank import blank_face

    x = float(bell_inner_center()[0])
    ps, info = FBR.brace("brace_fslide2_branch1", outer, branch1, x, FBR.radius_of("outer_tube"), None)
    # 1番管の側の座(seat_b)を 1番管の外面に沿わせる(2026-12-19 ユーザー指示「1番管との座との干渉は座の巻き付け方を1番管表面に沿わせて対処」):
    # 局所の円筒に巻くと、テーパ・曲がりの分 1番管に食い込んだ。ベル側の座と同じ作り: 1番管の外面を T_SEAT 厚くした殻を、wrap の輪郭(長手 = 1番管の周方向)で切る
    P2, u, tb = (np.array(info[k]) for k in ("P2", "u", "tb"))
    circ = np.cross(tb, -u)
    circ /= np.linalg.norm(circ)
    face = min(branch1.faces(), key=lambda f: f.distance_to(Vertex(*P2)))
    cutter = None
    for outward in (True, False):
        sol, _ = make_seat(face, blank_face(), SeatParams(point=tuple(P2), x_dir=tuple(circ), thickness=FBR.CUT_T, mode="wrap", outward=outward, long_axis="x"))
        sol = sol if not isinstance(sol, list) else sol[0]
        cutter = sol if cutter is None else cutter + sol
    nq = np.array(tuple(face.normal_at(Vertex(*P2).center())))
    sgn = 1.0 if (nq @ -u) > 0 else -1.0  # 面の法線が外管の側(−u)を向くなら +
    sb = Solid.thicken(face, sgn * FBR.T_SEAT) & cutter
    sb = sb.solids()[0] if len(sb.solids()) == 1 else sb
    ps = [(k, sb if k.endswith("_seat_b") else v) for k, v in ps]
    print(f"brace_fslide2_branch1: plane x {x:.3f}, outer axis point {[round(v, 3) for v in info['A']]}, branch 1 axis point {[round(v, 3) for v in info['B']]} "
          f"(r {info['rb']:.3f}), axis {[round(v, 4) for v in info['u']]}, core {info['core_len']:.3f}")
    return dict(ps)


def _tube_outer_brace(name, cl, tube, outer):
    """管(芯線 cl、外半径はその場の断面から)と抜差の外管(外径 outer_tube.OD の円筒の軸)の支柱(2026-12-19)。
    位置は管の芯線と外管の軸の最短距離の 2 点 A・B(支柱の位置を決める最近接点、ユーザー指示。両方の接線に直交)。芯の軸 u = (B − A)/|B − A|。
    座は 202611 の管どうしの支柱(brace_between)と同じく、それぞれの管の周方向に長く巻く(T_SEAT)。間が 2·T_SEAT + BRACE_CORE_MIN 以上なら芯、なければ座 2 枚で間を埋める。"""
    import numpy as np
    from build123d import Edge

    FBR = _fbr()

    rb = FBR.radius_of("outer_tube")
    pb, db = FBR.cylinder_axis(outer, rb, tuple(outer.bounding_box().center()))
    bb = outer.bounding_box()
    # 外管の範囲(bbox を軸に射影した区間)の軸の線分で探す(無限の軸だと外管の外で最近接になる)
    cs = [np.array(tuple(v)) for v in (bb.min, bb.max)]
    ws = sorted(float((c - pb) @ db) for c in cs)
    ax = Edge.make_line(tuple(pb + ws[0] * db), tuple(pb + ws[1] * db))
    A, ta, B = _nearest(cl, ax)
    ra = FBR.local_outer_r(tube, A, ta)
    return _brace_cyl_cyl(name, A, ta, ra, B, db, rb, bb)


def _outer_axis(outer):
    """抜差の外管の軸: (点, 向き, 半径, bbox を軸に射影した区間 (w0, w1))。"""
    import numpy as np

    FBR = _fbr()
    rb = FBR.radius_of("outer_tube")
    pb, db = FBR.cylinder_axis(outer, rb, tuple(outer.bounding_box().center()))
    bb = outer.bounding_box()
    ws = sorted(float((np.array(tuple(v)) - pb) @ db) for v in (bb.min, bb.max))
    return pb, db, rb, ws


def _brace_cyl_cyl(name, A, ta, ra, B, tb, rb, bb=None):
    """管 a(軸の点 A、向き ta、半径 ra)と管 b(軸の点 B、向き tb、半径 rb)の、A → B の線の上の支柱。座は各管の周方向に長く巻く(T_SEAT)。
    間が 2·T_SEAT + BRACE_CORE_MIN 以上なら芯、なければ座 2 枚で間を埋める。"""
    import numpy as np
    from build123d import Location, Plane

    FBR = _fbr()
    from brace_core import brace_core
    from brace_plate_wrap import seat_on_cylinder

    u = (B - A) / np.linalg.norm(B - A)
    gap = float(np.linalg.norm(B - A) - ra - rb)
    core = gap - 2 * FBR.T_SEAT >= BRACE_CORE_MIN
    t = FBR.T_SEAT if core else gap / 2
    seats = []
    for C, axv, r, d in ((A, ta, ra, u), (B, tb, rb, -u)):
        xd = d - (d @ axv) * axv
        seat, _ = seat_on_cylinder(r, 0.0, 0.0, t)
        seats.append(Location(Plane(origin=tuple(C), x_dir=tuple(xd / np.linalg.norm(xd)), z_dir=tuple(axv))) * seat)
    out = {f"{name}_seat_a": seats[0], f"{name}_seat_b": seats[1]}
    if core:
        out[f"{name}_core"] = Location(Plane(origin=tuple(A + (ra + t) * u), x_dir=tuple(ta), z_dir=tuple(u))) * brace_core(gap - 2 * t)
    rng = "" if bb is None else f", within the tube {bb.min.Y - 1e-6 <= B[1] <= bb.max.Y + 1e-6}; y range {bb.min.Y:.3f}..{bb.max.Y:.3f}"
    print(f"{name}: tube point {np.round(A, 3).tolist()} (r {ra:.3f}), outer tube axis point {np.round(B, 3).tolist()} (r {rb:g}{rng}), gap {gap:.3f}, axis {np.round(u, 4).tolist()}, "
          f"{np.degrees(np.arccos(abs(u @ ta))):.2f} / {np.degrees(np.arccos(abs(u @ tb))):.2f} deg to the tubes, seats t {t:.3f}" + (f", core {gap - 2 * t:.3f}" if core else ", no core (back to back)"))
    return out


def _ferrule_outer_brace(name, joint, outer):
    """桂(_body_joints の継ぎ目、幅の中央 = 継ぎ目の点)と抜差の外管の支柱(2026-12-19): 桂の軸の上の幅の中央の点 A から、
    外管の軸への垂線の足 B(外管の範囲に収める)。桂の外半径 = 管の外径 / 2 + 0.4(sized_ferrule)。"""
    import numpy as np

    sys.path.insert(0, str(ROOT / "cad/tubes/ocp"))
    import ferrule as F

    A, ta, d = _body_joints()[joint]
    ra = d / 2 + (F.OD - F.ID) / 2
    pb, db, rb, ws = _outer_axis(outer)
    w = float(np.clip((A - pb) @ db, ws[0], ws[1]))
    B = pb + w * db
    print(f"{name}: ferrule {joint} centre {np.round(A, 3).tolist()} (r {ra:.3f}); foot on the outer tube axis at {w:.3f} of {ws[0]:.3f}..{ws[1]:.3f}")
    return _brace_cyl_cyl(name, A, ta, ra, B, db, rb)


def _f3_edges():
    """F 管 3 の芯線の辺と、継ぎ目(x = F3_SPLIT_X)で終わる直線の番号 k(k まで F 管 3B、k + 1 から F 管 3A)。掃引はしない。"""
    import tubes as T
    from build123d import Box, Wire

    keep = T._tube, T._sweep_tube
    T._tube = lambda edges: (Box(1, 1, 1), Wire(edges))
    T._sweep_tube = lambda *a, **k: Box(1, 1, 1)
    try:
        es = list(T.f_tube_3()[1].edges())
    finally:
        T._tube, T._sweep_tube = keep
    k = next(i for i, e in enumerate(es) if e.geom_type.name == "LINE" and abs(e.position_at(1.0).X - T.F3_SPLIT_X) < 1e-6)
    return es, k


def _b_f3a_bb1l_brace(tube, outer):
    """F管3A と B♭ 第 1 抜差の −X 側の外管の支柱(2026-12-19 ユーザー指示「F管3AからBb第1抜差し外管の-x側にも支柱」):
    F管3A の芯線と外管の軸(外管の範囲)の最近接の位置。"""
    from build123d import Wire

    es, k = _f3_edges()
    return _tube_outer_brace("brace_f3a_bb1l", Wire(es[k + 1:]), tube, outer)


def _b_fslide1_f3ab_brace(outer):
    """F管抜差のもう 1 方の外管(f_slide_outer_tube_1)と F管3A・3B の桂(2026-12-19 ユーザー指示「F管抜差しのもう1方の外管からF管3A,Bを繋ぐ桂へ支柱。桂の幅中央の位置」)。"""
    return _ferrule_outer_brace("brace_fslide1_f3ab", "f3ab", outer)


def _b_ms_branch12_brace(outer):
    """主管抜差の短い方の外管と 1番管・2番管の桂(2026-12-19 ユーザー指示「主管抜差外管の短い方から1番2番管の接続桂へ支柱」)。"""
    return _ferrule_outer_brace("brace_ms_branch12", "branch12", outer)


def _b_branch1_bb3_brace(bell_M, tube, outer):
    """1番管と B♭ 第 3 抜差の +X 側の外管の支柱(2026-12-19 ユーザー指示「1番管とBb第3抜差外管の+X側の間にも支柱」)。"""
    import bell_place as BP

    return _tube_outer_brace("brace_branch1_bb3r", BP.apply(branch1_wire(), bell_M), tube, outer)


def _b_mouthpipe_bb1_brace(cl, tube, outer):
    """吹込管の太い端の側と B♭ 第 1 抜差の +X 側の外管の支柱(2026-12-19 ユーザー指示「吹込み管の太端側、Bb第1抜差外管+X側の間にも支柱」)。
    吹込管の芯線は太い端の側の半分(両端の外径で太い方を決める)の辺だけで探す。"""
    import numpy as np
    from build123d import Wire

    FBR = _fbr()
    es = cl.edges()
    ra0 = FBR.local_outer_r(tube, np.array(tuple(cl.position_at(0.002))), np.array(tuple(cl.tangent_at(0.002))))
    ra1 = FBR.local_outer_r(tube, np.array(tuple(cl.position_at(0.998))), np.array(tuple(cl.tangent_at(0.998))))
    if ra1 > ra0:
        es = list(reversed(es))
    half, acc, sel = cl.length / 2, 0.0, []
    for e in es:
        if acc >= half:
            break
        sel.append(e)
        acc += e.length
    print(f"mouthpipe ends outer r {ra0:.3f} / {ra1:.3f}: thick end at the {'start' if ra0 >= ra1 else 'end'}; searching {len(sel)} edges ({acc:.3f} of {cl.length:.3f})")
    return _tube_outer_brace("brace_mouthpipe_bb1r", Wire(sel), tube, outer)


def build(rot_pos: float | None = None):
    rot_pos = V4_REST_ROT if rot_pos is None else rot_pos
    from functools import partial

    parts = list(_cached("valves123", _valves123).items())
    parts += list(_cached("valve4", partial(_b_valve4, rot_pos), [rot_pos, V4_NOTCH_DIR_WORLD, V4.NOTCH_DIST, V4.NOTCH_LEN, V4.REVOLVER_OVER, V4.NECK_LEN, V4.REVOLVER_FOOT_EXTRA, V4.REVOLVER_CBORE_D, V4.REVOLVER_CBORE_DEPTH]).items())
    # 呼び名(2026-12-13 ユーザー指示): B♭ 管 1・2・3、B♭ 抜差頭、F 管 1(第 4 の 3 番 → 第 3 の 1 階左)
    for name, fn in (("bb_tube_3", "v4_to_v3_bb"), ("f_tube_1", "v4_to_v3_f"), ("bb_tube_2", "v1_bb_out_elbow"), ("bb_tube_1", "bb_tube_1")):
        parts.append((name, _cached(name, partial(_b_tube, fn))))
    sl = _cached("bb_slide", _b_bb_slide)
    # 外管・桂は表示しない(2026-12-13 ユーザー指示: モデルが見にくい)
    parts += [("bb_slide_inner_tube_2", sl["inner"]), ("bb_slide_inner_tube_1", sl["inner2"]), ("bb_slide_head", sl["bow"])]
    parts += [(f"bb_slide_{k}", v) for k, v in sl.items() if k.startswith(("outer", "ferrule"))]
    if SHOW_VALVE_FERRULES:
        parts += list(_cached("valve_ferrules", _b_valve_ferrules).items())
    if SHOW_LEVER4_LINE:
        parts.append(("lever4_line", _cached("lever4_line", _b_lever4_line, [LEVER4_LINE_202611, LEVER1_SHIFT_202611, LEVER4_HOLDER_DZ, LEVER4_HOLDER_JOINT, LEVER4_HOLDER_BACK, VALVE_FERRULE_OVER, VALVE_FERRULE_L_BY, LEVER4_ARC_R, LEVER4_PASS, LEVER4_STRAIGHT_EXT, LEVER4_TURN, LEVER4_DOWN_R, LEVER4_HOLDER_SHIFT, V4.Z0, V4.SHAFT_LEN, V4.REVOLVER_OVER, V4_Z, V4_X, V4_Y])))
    if SHOW_LEVER4_LINE:
        parts.append(("lever4_rod", _cached("lever4_rod", _b_lever4_rod, [LEVER4_LINE_202611, LEVER1_SHIFT_202611, LEVER4_HOLDER_DZ, LEVER4_HOLDER_JOINT, LEVER4_HOLDER_BACK, VALVE_FERRULE_OVER, VALVE_FERRULE_L_BY, LEVER4_ARC_R, LEVER4_PASS, LEVER4_STRAIGHT_EXT, LEVER4_TURN, LEVER4_DOWN_R, LEVER4_ROD_D, LEVER4_KEY_TUBE_OD, LEVER4_HOLDER_SHIFT, V4.Z0, V4.SHAFT_LEN, V4.REVOLVER_OVER, V4_Z, V4_X, V4_Y])))
        parts.append(("lever4_key_tube", _cached("lever4_key_tube", _b_lever4_key_tube, [LEVER4_KEY_TUBE_OD, LEVER4_KEY_TUBE_ID, LEVER4_HOLDER_SHIFT, LEVER4_HOLDER_JOINT, LEVER4_HOLDER_BACK,
                                                                                    LEVER4_HOLDER_DZ, VALVE_FERRULE_OVER, VALVE_FERRULE_L_BY])))
        parts.append(("lever4_finger_plate", _cached("lever4_finger_plate", _b_lever4_finger_plate, [LEVER4_LINE_202611, LEVER1_SHIFT_202611, LEVER4_HOLDER_DZ, LEVER4_HOLDER_JOINT, LEVER4_HOLDER_BACK, VALVE_FERRULE_OVER, VALVE_FERRULE_L_BY, LEVER4_ARC_R, LEVER4_PASS, LEVER4_STRAIGHT_EXT, LEVER4_TURN, LEVER4_HOLDER_SHIFT, V4_X, V4_Y])))
    if SHOW_ROTORS123:
        parts += list(_cached("rotors123", _b_rotors123, [REVOLVER123_EXTRA, REVOLVER123_CBORE]).items())
    if SHOW_LEVER123_LINKS:
        parts += list(_cached("lever123_links", _b_lever123_links, [LEVER_ARM, LEVER_ON, LEVER_BASE_BAR_L, REVOLVER123_EXTRA]).items())
    if SHOW_LEVER4_LINK:
        parts += list(_cached("lever4_link", _b_lever4_link, [V4_REST_ROT, V4_LINK_ARM, V4_NOTCH_DIR_WORLD, V4_X, V4_Y, V4_Z, V4.Z0, V4.SHAFT_LEN, V4.REVOLVER_OVER, LEVER4_LINE_202611, LEVER1_SHIFT_202611,
                                                           LEVER4_HOLDER_DZ, LEVER4_HOLDER_JOINT, LEVER4_HOLDER_BACK, LEVER4_HOLDER_SHIFT, VALVE_FERRULE_OVER, VALVE_FERRULE_L_BY,
                                                           LEVER4_ARC_R, LEVER4_PASS, LEVER4_STRAIGHT_EXT, LEVER4_TURN]).items())
    if SHOW_LEVER4_HOLDER:
        parts.append(("lever4_holder", _cached("lever4_holder", _b_lever4_holder, [LEVER4_HOLDER_SHIFT, LEVER4_HOLDER_JOINT, LEVER4_HOLDER_BACK, LEVER4_HOLDER_DZ, VALVE_FERRULE_OVER, VALVE_FERRULE_L_BY, LEVER4_GRIP, LEVER4_GRIP_W, LEVER4_GRIP_T])))
    if SHOW_LEVER_NUTS:
        h4 = dict(parts)["lever4_holder"]
        hb = h4.bounding_box()
        parts += list(_cached("lever_nuts", partial(_b_lever_nuts, h4), [LEVER_NUT, LEVER_NUT_HOLE, LEVER_ARM, LEVER_ON, LEVER_BASE_BAR_L,
                                                                       [round(v, 3) for v in (*tuple(hb.min), *tuple(hb.max))]]).items())
    parts += bell_parts()
    if SHOW_BRANCH2 == "ends":  # 芯線の両端の直線だけ(2026-12-17 ユーザー指示)
        import tubes
        from build123d import Wire

        e1, e2 = tubes.branch2_end_lines()
        parts += [("branch2_end_branch1", Wire([e1])), ("branch2_end_v4", Wire([e2]))]
    elif SHOW_BRANCH2 == "centerline":  # 芯線だけ(2026-12-17 ユーザー指示)。キャッシュしない(速いので、値を変えたらすぐ反映)
        import tubes

        parts.append(("branch2_centerline", tubes.branch2_centerline()))
    elif SHOW_BRANCH2:
        parts.append(("branch2", _cached("branch2", partial(_b_tube, "branch2"))))  # 2 番管
    parts += list(_cached("slides", _b_slides).items())
    if SHOW_BODY_FERRULES:
        parts += list(_cached("body_ferrules", _b_body_ferrules).items())
    if SHOW_VALVE_SLIDE_OUTERS:
        parts += list(_cached("valve_slide_outers", _b_valve_slide_outers).items())
    if SHOW_V3_BB_SLIDE:
        parts += [(f"v3_bb_slide_{k}", v) for k, v in _cached("v3_bb_slide", _b_v3_bb_slide).items()]
    if F3_CENTERLINE_ONLY:  # F 管 3 は芯線だけ(2026-12-13 ユーザー指示: 指示しやすいように)
        parts.append(("f_tube_3_centerline", _cached("f_tube_3_centerline", _b_f3_centerline)))
    for name, fn in (("main_aux_tube", "main_aux_tube"), ("f_tube_2", "f_tube_2")):
        parts.append((name, _cached(name, partial(_b_tube, fn))))
    # 吹込管(2026-12-14 ユーザー指示): model202611 の形を暫定で置く。まず芯線だけ
    import mouthpipe

    src = [f for f in (mouthpipe.SRC / "mouthpipe_a103_centerline.brep", mouthpipe.SRC / "mouthpipe202611_centerline.brep") if f.exists()]
    parts.append(("mouthpipe_centerline", _cached("mouthpipe_centerline", _b_mouthpipe_centerline, [(f.name, f.stat().st_mtime_ns) for f in src])))
    # 管も出す(2026-12-15 ユーザー指示)
    parts.append(("mouthpipe_wall", _cached("mouthpipe_wall", _b_mouthpipe_tube, [(f.name, f.stat().st_mtime_ns) for f in src])))
    if SHOW_MOUTHPIPE_ASSY:
        import numpy as np

        key = [(f.name, f.stat().st_mtime_ns) for f in src]
        w = dict(parts)["mouthpipe_centerline"]
        mp = _cached("mouthpipe_sleeve", lambda: _b_mouthpipe_sleeve(w), key)
        parts += list(mp.items())
        if SHOW_MOUTHPIECE:
            mpc = ROOT / "cad/mouthpiece/ocp/D176L28T45.py"
            parts.append(("mouthpiece", _cached("mouthpiece", lambda: _b_mouthpiece(w), key + [(mpc.name, mpc.stat().st_mtime_ns)])))
        wk = _cached("water_key", _b_water_key, key)
        # 補強板は、表示する吹込管(水抜きの穴をあけた壁)の外面から作る(内面がその外面と同じ曲面になる)
        parts.append(("mouthpipe_plate", _cached("mouthpipe_plate", lambda: _b_mouthpipe_plate(w, wk["mouthpipe_wall"]), key + [MP_PLATE_THICK_EXT, "outer_shell_wk2"])))
        parts = [(k, wk["mouthpipe_wall"] if k == "mouthpipe_wall" else v) for k, v in parts]
        parts += [(k, v) for k, v in wk.items() if k != "mouthpipe_wall"]
        if SHOW_MOUTHPIPE_STAY and "bell03_bell_wall" in dict(parts):
            M = bell_matrix()
            dd = dict(parts)
            dd = {k: dd[k] for k in ("mouthpipe_sleeve", "mouthpipe_receiver_ferrule", "mouthpipe_centerline")} | {"mouthpipe_wall": _cached("mouthpipe_wall", _b_mouthpipe_tube, key)}
            parts.append(("mouthpipe_stay", _cached("mouthpipe_stay", lambda: _b_mouthpipe_stay(M, dd, dict(parts)["bell03_bell_wall"]), key + [np.round(M, 9).tolist()])))
    mr = mouthpipe.SRC / "mouthpipe_a103.json"
    if SHOW_ENTRY_RIM_LINE and mr.exists():  # 補助線(2026-12-14 ユーザー指示): 吹込管の入口 M とベルの縁の近接点 R を結ぶ直線。同日、消す
        import json

        from build123d import Edge, Vector

        d = json.loads(mr.read_text())
        parts.append(("mouthpipe_entry_rim_line", Edge.make_line(Vector(*d["R"]), Vector(*d["M"]))))
    if not F3_CENTERLINE_ONLY:  # F 管 3 は x 17.5 で 3A(第 1 側)・3B に分けた部品で(2026-12-13 ユーザー指示)
        parts += list(_cached("f_tube_3_parts", _b_f3_parts).items())
    if SHOW_BELL_RIM and "bell03_bell_wall" in dict(parts):  # 最後に: 支柱などの計算は元のベル(faces の番号)のまま
        import numpy as np

        rim = _cached("bell_rim", lambda: _b_bell_rim(bell_matrix()), [np.round(bell_matrix(), 9).tolist()])
        parts = [(k, rim["bell03_bell_wall"] if k == "bell03_bell_wall" else v) for k, v in parts]
        parts += [(k, v) for k, v in rim.items() if k != "bell03_bell_wall"]
    if SHOW_FINGER_HOOKS:  # F・B♭ 第 2 抜差の引手環(2026-12-19 ユーザー指示「F,Bbの第2抜差に引手環をつける。202611共通」): model202611 の bb2_finger_hook.finger_parts
        sys.path.insert(0, str(ROOT / "cad/model202611/valve_assy/f2_slide/ocp"))
        sys.path.insert(0, str(ROOT / "cad/model202611/valve_assy/bb2_slide/ocp"))
        import bb2_finger_hook as BFH

        d0 = dict(parts)
        fh = BFH.finger_parts({"F2_bow": d0["F2_bow"], "Bb2_bow": d0["Bb2_bow"]})
        for n, x in fh:
            print(f"{n}: valid {x.is_valid}, volume {x.volume:.3f}")
        parts += fh
    if SHOW_VALVE_BRACES or SHOW_BRANCH2_BELL_BRACE:
        d = dict(parts)
        bbk = lambda ns: [[round(v, 3) for v in (*tuple(d[n].bounding_box().min), *tuple(d[n].bounding_box().max))] for n in ns]  # noqa: E731
    if SHOW_VALVE_BRACES:
        ns = sorted(n for n in d if re.search(r"(outer_tube_[LR]|ferrule_[LR]|_bow)$", n) and re.match(r"(Bb|F)\d_|v3_bb_slide_", n))
        parts += list(_cached("valve_braces", partial(_b_valve_braces, {n: d[n] for n in ns}), [bbk(ns), BOW_BOTTOM_BRACES]).items())
    if SHOW_BRANCH2_BELL_BRACE:
        parts += list(_cached("branch2_bell_brace", partial(_b_branch2_bell_brace, d["branch2"], d["bell03_bell_wall"]),
                              [bbk(["branch2", "bell03_bell_wall"]), FBR_T_SEAT_KEY, BRACE_CORE_MIN]).items())
    if SHOW_MORE_BRACES:  # 2026-12-19 ユーザー指示: 吹込管とベル、1番管と B♭ 第 3 の +X 側の外管、吹込管の太い端の側と B♭ 第 1 の +X 側の外管
        import numpy as np

        d = dict(parts)
        bbk = lambda ns: [[round(v, 3) for v in (*tuple(d[n].bounding_box().min), *tuple(d[n].bounding_box().max))] for n in ns]  # noqa: E731
        k0 = [FBR_T_SEAT_KEY, BRACE_CORE_MIN]
        parts += list(_cached("mouthpipe_bell_brace", partial(_b_mouthpipe_bell_brace, d["mouthpipe_centerline"], d["mouthpipe_wall"], d["bell03_bell_wall"]),
                              [bbk(["mouthpipe_wall", "bell03_bell_wall"]), MP_BELL_SEAT_A_LEN] + k0).items())
        parts += list(_cached("branch1_bb3_brace", partial(_b_branch1_bb3_brace, bell_matrix(), d["bell03_branch1_wall"], d["v3_bb_slide_outer_tube_R"]),
                              [bbk(["bell03_branch1_wall", "v3_bb_slide_outer_tube_R"]), np.round(bell_matrix(), 9).tolist()] + k0).items())
        parts += list(_cached("f1_bell_brace", partial(_b_f1_bell_brace, d["f_tube_1"], d["bell03_bell_wall"]),
                              [bbk(["f_tube_1", "bell03_bell_wall"]), F1_BELL_BRACE_X] + k0).items())
        parts += list(_cached("f4_bell_brace", partial(_b_f4_bell_brace, d["f_tube_2"], d["bell03_bell_wall"]),
                              [bbk(["f_tube_2", "bell03_bell_wall"])] + k0).items())
        parts += list(_cached("fslide2_branch1_brace", partial(_b_fslide2_branch1_brace, d["f_slide_outer_tube_2"], d["bell03_branch1_wall"]),
                              [bbk(["f_slide_outer_tube_2", "bell03_branch1_wall"]), np.round(bell_matrix(), 9).tolist()] + k0).items())
        ms = min(("main_slide_outer_tube_1", "main_slide_outer_tube_2"), key=lambda n: max(np.array(tuple(d[n].bounding_box().size))))
        print(f"main slide shorter outer tube: {ms}")
        for nm, fn, o in (("fslide1_f3ab_brace", _b_fslide1_f3ab_brace, "f_slide_outer_tube_1"), ("ms_branch12_brace", _b_ms_branch12_brace, ms)):
            parts += list(_cached(nm, partial(fn, d[o]), [bbk([o, "ferrule_f3ab", "ferrule_branch12"])] + k0).items())
        parts += list(_cached("f3a_bb1l_brace", partial(_b_f3a_bb1l_brace, d["f_tube_3a"], d["Bb1_outer_tube_L"]),
                              [bbk(["f_tube_3a", "Bb1_outer_tube_L"])] + k0).items())
        parts += list(_cached("mouthpipe_bb1_brace", partial(_b_mouthpipe_bb1_brace, d["mouthpipe_centerline"], d["mouthpipe_wall"], d["Bb1_outer_tube_R"]),
                              [bbk(["mouthpipe_wall", "Bb1_outer_tube_R"])] + k0).items())
    return parts


SHOW_BELL_RIM = True  # ベル太端のフチ巻(2026-12-17 ユーザー指示)


def _b_bell_rim(M):
    """model202611 の bell_assy/ocp/bell_rim.placed_parts と同じ(ベルの設計の座標で作り M で置く)。表示のベルはリムを切ったものに差し替える。"""
    with _model202611_path():
        import bell_rim as BR

        return {n: s for n, s, _ in BR.placed_parts(M)}


def main():
    from ocp_vscode import Camera

    from claude_cad.viewer import show

    parts = build()
    if "--press" in sys.argv:  # 第 4 レバーを押した姿勢(ローターの角度、既定は F の位置 ROT_F)。uv run python valve_layout.py --press [角度]
        i = sys.argv.index("--press")
        deg = float(sys.argv[i + 1]) if i + 1 < len(sys.argv) and not sys.argv[i + 1].startswith("--") else (V4.ROT_F if V4_REST_ROT == 0 else -V4_REST_ROT)  # 静止の反対の位置へ
        parts = lever4_pressed(parts, deg)
    v1 = dict(parts)["valve1_case"]
    v4 = dict(parts)["valve4_case"]
    print(f"valve 4 at ({V4_X:g}, {V4_Y:g}), ports plane Z {V4_Z:g}, rot {V4_ROT:.3f}; valve 1 to valve 4 axis distance {math.hypot(V4_X - V1_X, V4_Y):.3f}")
    if "--check" in sys.argv:
        print(f"case-to-case gap {v1.distance_to(v4):.3f}")
    print("port directions (world, deg from +X):", {f"{k} {n}": round(port_world_angles()[n], 1) for k, n in PORT_NO.items()})
    d = dict(parts)
    for i, (toward, up) in (BENT.items() if "--check" in sys.argv else ()):  # 距離・重なりの計算は --check のときだけ(重い)
        n = PORT_NO[i]
        k = d[f"valve4_knuckle_{i}_{n}"]
        _, phi = V4.bent_knuckle(n, toward - V4_ROT, up)
        for m in [m for m in d if "_ferrule_" in m and not m.startswith("valve4_")]:
            print(f"  gap to {m}: {k.distance_to(d[m]):.3f}")
            if f"valve4_ferrule_{i}_{n}" in d:
                f = d[f"valve4_ferrule_{i}_{n}"]
                x = f & d[m]
                print(f"  ferrule {i} to {m}: gap {f.distance_to(d[m]):.3f}, overlap {x.volume if x is not None else 0:.3f}")
        near = sorted((k.distance_to(s), m) for m, s in parts if m != f"valve4_knuckle_{i}_{n}" and m not in ("valve4_rotor",))[:3]
        print(f"knuckle {i} ({n}): twist {phi:.3f}, valid {k.is_valid}; nearest {[(m, round(x, 3)) for x, m in near]}")
    col = ["#303030" if "stopper_rubber" in n else "#c8c8d0" if n == "mouthpiece" else "#ff4040" if n == "mouthpipe_entry_rim_line" else "#c0c0c0" if n == "bell_rim_wire" else "#ff00ff" if n == "lever4_line" else "#d4a84a" if n.startswith("bell03") else "#e0c070" if "_ferrule_" in n else "#c8a040" if n.endswith("_case") else "#4080d0" if n.endswith("rotor") else "#c0c0c8" if n.endswith("cap") else "#d8b860" for n, _ in parts]
    show(*[s for _, s in parts], names=[n for n, _ in parts], colors=col, reset_camera=Camera.KEEP)


if __name__ == "__main__":
    # モジュール名を valve_layout にそろえて動かす(__main__ のままだと、tubes から import した valve_layout と別物になり、
    # キャッシュの依存の記録が実行の仕方で変わって毎回外れていた、2026-12-13)
    sys.path.insert(0, str(Path(__file__).resolve().parent))
    import valve_layout

    valve_layout.main()
