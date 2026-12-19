"""model_a103 の植込どうしをつなぐ管(外径 12.8 / 内径 12.0)。どの管も、第 4 の口の表示用の枝管(ケースの外面から 4.5)の先から始める
(2026-12-13: 口の枝管と 1 本続きにしたら、枝管の出口の境界線が見えなくなった、ユーザー指摘)。曲がる所は、両端の直線と G2 連続の
5 次 Bézier(両端の 2 つの制御点を直線の上に置く)。制御点の間隔 H0・H1 は、芯線の最小曲げ半径が最大になる値(探した値を書いておく)。

呼び名(2026-12-13 ユーザー指示): B♭ 管 1 = bb_tube_1、B♭ 抜差頭 = 第 1 の B♭ 右の抜差の U 字管、B♭ 管 2 = v1_bb_out_elbow(第 1 につながる L 字)、
B♭ 管 3 = v4_to_v3_bb(第 3 と第 4 をつなぐ B♭ 迂回管)、F 管 1 = v4_to_v3_f(第 4 と第 3 をつなぐ F 迂回管)、主管補助管 = main_aux_tube(第 4 の 5 番 → 主管抜差の中管)、F 管 3 = f_tube_3(F 管抜差の中管 1 → 1番管の内側を 1 回転 → (この先は未定)第 1 の F 右)、F 管 4 = f_tube_2(第 4 の 6 番 → F 管抜差の中管 1。2026-12-13 に F 管 4 と命名)。

- v4_to_v3_bb(): 第 4 の 4 番(B♭ 迂回への出口、-X 向き)→ 第 3 の 2 階(B♭ 管の階、Z 34)の左の枝管(+Y へ曲げたもの)の先。
  -X の直線を X = -17.5 まで、間は Bézier(Z の高さの差もここで付ける。H0 13.5・H1 4.5)、第 3 の枝管へ -Y の直線 5(2026-12-13)。
- v4_to_v3_f(): 第 4 の 3 番(F からの回収口、120°)→ 第 3 の 1 階(F 管の階、Z 17)の左の枝管の先。第 4 側の直線 5、第 3 側の直線 5、
  間は平面で見て 1 つの円弧(半径は x = −45 の線に接する条件で決まる)、z は円弧の間で 5 次の階段で下がる(2026-12-13)。
- v1_bb_out_elbow(): 第 1 の 2 階(B♭ 管の階)の右(+X)の枝管の先につなぐ L 字の管。+X の直線 5、半径 9 の円弧、-Y の直線 5(2026-12-13)。
  v1_bb_outer(): その先に外管(差し込み 4、全長 40、つばは -Y の先)(2026-12-13)。
  v1_bb_slide(): 抜差(外管 L40・中管 L41・桂 L10・頭管 u_bow(38)、+X 側へ折り返す)。表示は中管と頭管だけ(2026-12-13)。
"""

from __future__ import annotations

import math
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
sys.path.insert(0, str(HERE))
sys.path.insert(0, str(ROOT / "cad/valves/ocp"))

OD, ID = 12.8, 12.0
X_STRAIGHT_END = -17.5
END_STRAIGHT = 5.0
H0, H1 = 13.5, 4.5  # v4_to_v3_bb の Bézier(0.5 刻みで探した。最小曲げ半径 10.935)
F1_Z_HOLD_X = -17.5  # 2026-12-16 ユーザー指示「V4側と同じ高さの範囲をx=-17.5まで広げる」(0 → −17.5)。 v4_to_v3_f: 第 4 側から x がこの値になるまで Z を V4_Z のまま保ち、その先で第 3 の階へ下げる(2026-12-16 ユーザー指示「F管1のV4に入っている方、少なくともX=0ぐらいまで同じZ高さを保つ」。前は円弧の始めから下げていた)
F1_V4_STRAIGHT_MIN = 13.0  # 第 4 側の直線の長さの下限(逆算は 1.474 なので、この値がそのまま直線の長さ)。5(2026-12-17「5mmは確保する」)→ 13(2026-12-18 ユーザー指示「F管1のV4側の直線部長さを13mmにする」)
F1_PLAN_LEN = 157.0  # 2026-12-17: 第 4 側の直線を 5 にしたとき(F1_V4_STRAIGHT_MIN)、平面の形のずれが最小(前の芯線から 0.315。160.58: 2.19、158: 0.55、156: 0.81)。芯線 180.234 → 180.200。 v4_to_v3_f: 曲がりの平面の長さ。曲がりは平面で見て、曲率 0 から直線的に増える部分 → 曲率一定 → 減って 0(両端の直線と G2)。
# 曲率が一定の所の半径と増減の長さは、両端の位置・向きから解く(2026-12-16 ユーザー指示「F管1の曲がっている部分の+Y張り出しを大きくして全長を稼ぐ」→ 円弧の半径を膨らませた形(膨らみ 15、平面の最小曲率半径 38.4)→「Zから見た時の曲率をもう少し下げたい」: 同じ長さのまま、曲率の最大を最小にする形に。最小曲率半径 46.6。もとの 1 つの円弧は長さ 139.0、半径 53.06)
F1_V3_STRAIGHT = 10.0  # v4_to_v3_f の第 3 側の直線の長さ。第 4 側の直線の長さは、これから逆算する(1 つの円弧が両方の直線に接する)。2026-12-16 ユーザー指示「F管1のV3からの直線、とりあえず10にしてみて」(28.5 → 10、第 4 側の直線 20 → 1.47)。それまでの第 4 側の直線 F_START_STRAIGHT の経過: 2026-12-16 ユーザー指示「F管1のV3からの直線長さを減らす。もっと早く+Z側に上げる」: 20 → 10。 v4_to_v3_f の第 4 側の直線(10 → 5、2026-12-13。5 → 20、2026-12-16 ユーザー指示「V3 からの直線部を +15」: 円弧が +Y へ 15 上がり、第 3 側の直線 13.5 → 28.5、半径 52.1 → 48.1)。そのあと平面で見て 1 つの円弧(前は 5 次 Bézier、H 30・43 → 18.5・27.5 → 29・10)
ELBOW_STRAIGHT, ELBOW_R = 5.0, 9.0  # v1_bb_out_elbow
OUTER_INSERT, OUTER_LEN = 4.0, 40.0  # v1_bb_outer: L 字の管の先に被せる外管の差し込み、全長
BB_SLIDE_INNER2_EXTRA = 10.0  # B♭ 抜差の中管のうち B♭ 管 1 につながる方(inner2)を、管の先(+Y)へ伸ばす量(2026-12-16 ユーザー指示「Bb管1の-Y側の直線長さを5mmにする。その分その先の中管1の長さを10mm増やす(+Y側に2つの間の隙間が10mm上がる)」)
BB1_STRAIGHT_SLIDE, BB1_STRAIGHT = 5.0, 5.0  # 2026-12-16 ユーザー指示: 抜差側の直線 15 → 5(中管を 10 伸ばした分、直線の終わりの位置は同じ)。 bb_tube_1: 抜差側の z の変わらない直線(5 → 15、2026-12-13: z の変位の始まりが早すぎた)、第 4 側の直線
BB_SLIDE_INNER_LEN = 20.0  # 2026-12-17 ユーザー指示で 15 にしたが「Bb抜差しとF抜差しの先の5mmの変更はもとに戻す」で 20 に戻した。 B♭ 抜差の中管(2 本とも)の長さ。41 → 20(2026-12-14 ユーザー指示: 管の先(+Y)の端はそのまま、頭を +Y へ上げて全長を縮める)
BB1_H0, BB1_H1 = 12.0, 6.0  # bb_tube_1 の Bézier の制御点の間隔(0.25 刻み): +X へ張り出さず、y が抜差側から第 4 へ単調に増える(第 4 から +X へ出た後に一度 +Y へ振れない。2026-12-14 ユーザー指示)条件で最小曲げ半径が最大(8.78)。前は 13.75・4.0(7.23、y が口より 0.14 上へ振れた)
MAIN_AUX_STRAIGHT, MAIN_AUX_GAP, MAIN_AUX_H0, MAIN_AUX_H1 = 5.0, 1.0, 11.0, 7.0  # 2026-12-16 ユーザー指示「直線はそれぞれ5mm必要。その間を最小限にしたかった」: 直線 5 に戻し、H は 1 刻みで最小曲げ半径 10 以上の最短 (11, 7)(芯線 50.552、最小曲げ半径 10.05。上限は 10.31)。その前: 2026-12-16 ユーザー指示「主管補助管、もっと最小限の長さで両端を繋ぐ」: 直線 5 → 1、H は 1 刻みで最小曲げ半径 11 以上の最短(芯線 52.746 → 44.297、最小曲げ半径 6.22 → 11.31。中管 y 0 で)。それまで: main_aux_tube(H は 0.5 刻みで探した。中管 y −10 で最小曲げ半径 11.13。y 0.5 のときは 12.5・6、10.93)  # main_aux_tube
F2_OFFSET, F2_STRAIGHT, F2_IN, F2_OUT, F2_H_IN, F2_H_OUT = 6.4 + 3.6, 5.0, 0.0, -30.0, (16.0, 13.0), (13.0, 34.0)  # 出口 −20° → −30°(F4_PARTS: ベル平面を y −90 近くまで)。 入口 10° → 0°、H (21, 6) → (16, 13)(2026-12-13: (129, 13) 付近の角を緩める。入口の曲線の最小曲げ半径 20.6 → 40.4、B♭ 管 1 と 0.70・2 番管と 0.68)。 中管 2 へ: 出口 −20/−30/−40° → 平面図の最小曲げ半径 79.7/58.4/35.1、−50° 以下は中管より −Y へ出る
F4_FLAT_TO_Y = None  # 使わない(F4_PARTS へ。2026-12-13 まで −113: z 48 のまま F 管 3 の下へ逃がしていた)
# F 管 4 を部分に分けて高さを付ける(2026-12-13 ユーザー指示: F 管 3 の上(+Z)を通す。中間はベル平面の中の曲げ)。
#   A: 第 4 〜 y −10 は z 48(完成とみなす)。B: y −10 〜 −55 でベル平面へ上げる。C: y −55 〜 −90 はベル平面の上。
#   D: y −90 から上げ、出口の曲線の x 70 で中管 2 の高さに達し、そこから中管 2 までは水平(F 管 3 と交わる所では完全に上)。
# B の終わり −45/−50/−55/−60 → 最小曲げ半径 14.2/17.6/21.6/26.1。弧は出口 F2_OUT = −30°(y −86)まで。
# 2026-12-13 ユーザー指示: 段々になったので、中間部をベル平面に乗せる指定は撤回。B〜D は 1 つの smootherstep で z を徐々に上げる
# (F4_PARTS[1:3] = None)。前は (−10, −55, −90, 70)。
F4_PARTS = None  # 2026-12-16 ユーザー指示(F 管 4 の見直し)で使わない。前は (-10.0, None, None, 70.0)
F2_H_IN, F2_H_OUT = (18.0, 8.0), (28.0, 13.0)  # 2026-12-16 ユーザー指示「V4側の直線の後Y値がすこし上がるのが良くない。直線よりYは一貫して下がるように」: 円弧の端 y −5 で、y が単調に下がる中で最小曲げ半径が最大の H_IN(2 刻み。23.4)。y 0/−2.5/−7.5/−10 では 17.8/20.3/26.4/28.7。その前: 2026-12-16 F 管 4 の見直しで、3 刻みで最小曲げ半径が最大の値(入口 15.5、出口 47.0)。前は (16, 13)・(13, 34)
F2_PLANE_OFFSET = 6.0  # 2026-12-17 ユーザー指示「F管4側のオフセットを6に抑え、そのために2番管の方を-Z側に6程度中央部で下げる」: 10.6 → 6(2 番管は BRANCH2_LIFT −6、F 管 4 との距離 1.72)。その前: 2026-12-17 ユーザー指示: F 管 4 の円弧(y −5〜−90)をベル平面から +Z 側にずらし、2番管(平面の U 字)との最小距離 0.2 程度を 0.2 刻みで探索。円弧だけなら 5.8(0.22)だが、入口のつなぎが U の脚(x 127.5, y 10)を越える所で交差 → F2_ENTRY_RISE 0.6 で越える所を円弧の高さにして、10.4: 0.115、10.6: 0.311(芯線からの見積もり)
F2_ARC_Y, F2_OFFSET_NEW = (-5.0, -90.0), 6.4 + 3.4  # 2026-12-16 y が単調に下がるように 0 → −5。 2026-12-16 ユーザー指示「ベル平面内の範囲の+Y側を5mm下げる」: y 5 → 0。 2026-12-16 ユーザー指示「F管4の設計を大きく見直す。y in [-90,5]の範囲はベル平面内で、ベル内円を内側に6.4+3.4オフセットした円弧を芯線とする。-Y側はそこからF管抜差し側の直線につながる。+Y側はV4側の直線へ」: 円弧の両端をワールドの y で決める(F2_IN・F2_OUT・F2_OFFSET は使わない)
F2_ENTRY_RISE = 0.6  # F 管 4 の入口側のつなぎの高さを、Bézier のパラメータ u がこの値になるまでに円弧の高さ(円弧の接線の延長)へ上げる(7 次 smootherstep、2026-12-17。2 番管の U の脚を上から越えるため)。None = Bézier のまま
F4_EXIT_RISE = 0.87  # 2026-12-17 ユーザー指示「うねらないようにする」: F 管 3B との距離(芯線から見積もり)0.85: 0.50、0.87: 0.26、0.875: 0.20、0.88: 0.14、0.9: −0.09 → 0.87(出口側の最小曲げ半径 59.0、F 管 4 の芯線 276.178)。 F 管 4 の出口側のつなぎの高さを、長さの割合 t がこの値になるまでに中管 2 の高さ(端の直線の z)へ上げる(7 次 smootherstep で Bézier の高さと混ぜるので、z は単調に上がる。平面図はそのまま)
F4_EXIT_LIFT, F4_EXIT_T = 0.0, (0.0, 1.0, 0.5)  # 2026-12-17 ユーザー指示「Zが持ち上がった後、中管につながっていく部分で再び下がってうねっているので、うねらないようにする」で使わない(F4_EXIT_RISE へ)。前は 6.8: 2026-12-17 ユーザー指示「F管4が3Bと交差するところで干渉しているので、Z側を持ち上げる」: F 管 3B との距離(芯線から見積もり)0: −5.65、6.6: 0.03、6.8: 0.20、7: 0.37 → 6.8(出口側の最小曲げ半径 71.2 → 49.1、F 管 4 の芯線 275.290 → 276.103)。 F 管 4 の出口側のつなぎ(円弧の端 → 中管 2 の手前の直線)の中間部をワールドの +Z へ持ち上げる量と山の範囲 (t1, t2, 傾斜の幅)。t は出口の曲線の長さの割合、LIFT·g((t − t1)/rr)·g((t2 − t)/rr)(g は 7 次 smootherstep)。F 管 3B を上から越えるため(2026-12-17)
F2_DIP = 0.0  # F 管 4 の入口側の曲線を Z へ下げる量。0 = 下げない(10 にしたら B♭ 管 1 と当たったので戻した、2026-12-13)  # f_tube_2
BRANCH2_Y_DOWN = None  # 2026-12-17 ユーザー指示「2番管の直線を単純なU字で結ぶ」: 平面の U 字(高さの付け直しをしない)。その前 22.09。 2番管: 1番管の端の水平面を、芯線の y がここに来るまで保ち、そこから第 4 の 2 番へ下げる。None = 両端と X 軸を含む平面の U 字
BRANCH2_DIP = None  # 2026-12-17 ユーザー指示「方針を変える。2番管は単純な平面U字にする」。その前 (-24.99, 6.49, 50.90, 40.891)。 2026-12-17 張り出し +3 で解き直し(交点 y 6.49、F 管 4 の芯線 z 55.54)。その前 (−24.99, 9.81, 50.90, 39.541)。 2026-12-17 ユーザー指示「F管4と交差する位置でのZを(上げて→)下げる」(68.595 → 39.541): U の曲がり全体で、平面での交点(y 9.85、F 管 4 の芯線 z 53.95)を頂点に芯線同士の最小距離 13。「単純なU字」のときは None。その前 (-19.3, 13.68, 49.9, 37.355)。 2026-12-17 V4_Z 46 → 46.5 で解き直し(交点 (122.49, 13.68)、F 管 4 の芯線 z 51.28)。その前 (−19.3, 13.7, 49.9, 37.007)。 2026-12-17 ユーザー指示「F管4の芯線の上を通る(Z値としては下)位置で芯線同士の距離が13」「その位置で接線ベクトルはほぼXY平面と平行」: 谷の底 y_m を平面での交点(122.49, 13.70)に、z_m は芯線同士の最小距離がちょうど 13 になる値。その前 (−19.3, 20.3, 49.9, 32.6): 2026-12-16: 2番管を F 管 3A の上・F 管 4 の下に通す谷。隙間(芯線の距離 − 外半径 2 つ)の小さい方が最大で、3D の最小曲げ半径 12 以上(F 管 3A 2.28・F 管 4 2.28、12.0)。 2番管の z の谷 (y_a, y_m, y_b, z_m)(2026-12-16 ユーザー指示「2番管を作り直します。F管3AとF管4の間を通してV4につなぎます」)。None なら BRANCH2_Y_DOWN の形
BRANCH2_RECT = None  # 2026-12-17 ユーザー指示「丸いUに戻す」(131.5 では角が F 管 4 の円弧に近く、芯線距離 13 が取れない。128.5 以下なら取れるが谷が深い)。 2番管の平面形を F 管 3A と同じ 5 次 Bézier の U 字に: (+X 側の芯線の x,)。None なら u_bow。2026-12-17 ユーザー指示「さらに+1」(u_bow では高さ 44 が解けない)「Zから見た時の形状をもう少し四角っぽく」
BRANCH2_H_CUT, BRANCH2_RMIN = -1.0, 20.0  # 2026-12-17 ユーザー指示「2番管のU字を作った時、ベルと干渉するようならXの張り出しを調整」: 平面の U 字で −4.544(x 131.01)はベルの細い所(L ≈ 673、⌀22.3)に −2.40 → −1(x 127.47、ベルとの距離 0.52、芯線で見積もり)。 2026-12-17 ユーザー指示「Xの張り出しを8mm足す」→「5mmにします」(−1.544)→「今より+3mm」(−4.544)→「さらに+1」(−5.544)。8 のとき(3.456 → −4.544、標準より 4.544 高い。u_bow は下限 15 では解けず 20 で解けた、実際の最小曲げ半径 36.3)。 2026-12-17 ユーザー指示「芯線のXの張り出し位置をF管3Aとまず揃えます」: x の最大を F 管 3A の U(122.500)に。その前 12(x 114)。 2026-12-16 2番管の作り直し: U を F 管 3A の U(x 122.5)の内側へ(x の最大 114)。その前 2番管の U の高さ(+X 側の張り出し)を標準から下げる量と、そのときの最小曲げ半径の下限(2026-12-16 ユーザー指示: 6 → さらに 4 減らして 10。下限 30 では高さが 3.5 しか下がらないので 23 に。最小曲げ半径 23.4)
BRANCH2_LIFT, BRANCH2_T = -4.5, (0.0, 1.0, 0.5)  # 2026-12-17 ユーザー指示「下げ量を調整して0.2程度にしてください」: F 管 4 との距離 −4.2/−4.4/−4.5/−4.6: −0.06/0.14/0.24/0.34 → −4.5(ベルと 1.73、芯線 133.602)。その前: 2026-12-17 ユーザー指示「F管4側のオフセットを6に抑え、そのために2番管の方を-Z側に6程度中央部で下げる」: 中央で −6 の山(両端の直線の間全体、中央が最大)。F 管 4 との距離(芯線から見積もり)−4: −0.25、−5: 0.73、−6: 1.72。ベルと 2.23。その前: 0 = 平面の中の U 字(2026-12-13 ユーザー指示で平面に戻した)。6.5 は #43 の値  # branch2 の中間部を +Z へ持ち上げる量と、台形の範囲 (t1, t2, 傾斜の幅)
F3_STRAIGHT, F3_GAP, F3_JOIN_S, F3_H = 5.0, 2.0, 100.0, (20.0, 27.5)  # 2026-12-16 ベルの Y −23 → −35 に合わせて (25, 35) → (20, 27.5)(x の最大 80.6、最小曲げ半径 23.4)。 f_tube_3(2026-12-16 ユーザー指示: F 管の全長を F 管 3B の face4・8・12 で調整、face4 を +X へ張り出す。H (17.5, 25) → (32.5, 42.5)(x の最大 101.0、F 管 4 と干渉)→ F 管 1 側でも稼ぐことにして (25, 35): つなぎの x の最大 76.8 → 89.9、最小曲げ半径 21.2 → 28.4。2026-12-13: F の中管 1 を +X へ 15 伸ばし、edge1 の +X への張り出しを小さく。合流 s 75/100/125 で最小曲げ半径 20 以上の張り出しの最小 x 81.2/76.8/76.3 → s 100、x 76.8、最小曲げ半径 21.1。その前は s 75・32.5・20)
F3_SPLIT_X = 10.0  # 2026-12-17 ユーザー指示「F管3A,Bの継ぎ目位置をx=10に変更」: 45 → 10。その前 2026-12-17 ユーザー指示「F管3のA,Bの間に桂。間はx=45だ、ということにします」: 17.5 → 45(継ぎ目に桂、valve_layout.BODY_FERRULES)。 F 管 3 を 2 つの部品に分ける x(O の先の直線の上、2026-12-13 ユーザー指示)。第 1 側が 3A、F の中管 1 側が 3B
F3_V1_STRAIGHT = 10.0  # 第 1 の F 右の枝管の出口から出す直線(30 → 10、2026-12-13 ユーザー指示)
F3_DIP, F3_DIP_U = 0.0, 0.6625  # f_tube_3: F 管 4 の下をくぐる谷。0 = なし(2026-12-13 ユーザー指示: うねりをやめ、F 管 4 を逃がす。その前は 6.5)
F3_LEAVE_X, F3_C_END, F3_C_H = -58.236, (0.0, -70.0), (20.0, 37.5)  # 2026-12-18 ユーザー指示(F 管 1 の +Y の張り出しを 10 下げて短くなった分を F 管 3B の −X の張り出しで): −45 → −58.236(F 管 3 588.984 → 600.844、+11.860 ≈ F 管 1 の −11.843。x の最小 −66.491 → −74.519)。 2026-12-16 ユーザー指示「(C 字の −X 側の)曲がりかたの曲率をもう少し一定に近づける。最大曲率を下げたい」: H (32.5, 35) → (20, 37.5)(2.5 刻みで最小曲げ半径が最大。24.6 → 34.4、x の最小 −66.5。1番管の水平部 y −25 で)。 2026-12-16 ユーザー指示「F管3の水平部は-70にします」(−75 → −70)。 2026-12-16 ユーザー指示「1番管、F管3などの水平部への条件をまず撤回」: 均等配置の −71 → その前の −75。 2026-12-16 ユーザー指示「1番管の水平部は-50にしよう。F管3の位置は再計算」: −50 と −92 の中点 −71。 2026-12-16 ユーザー指示「1番管の水平部、F管3の水平部、F抜差中管1の水平部のY値を均等配置となるよう、F管3水平部をきりのよい数字で」: 1番管 −41.041 と中管 1 −92 の中点 −66.52 → −66.5。 2026-12-16 ユーザー指示「F管3の水平部のYを15下げる」(−60 → −75)。 2026-12-16 ユーザー指示「F管3の水平のYを-60にする」(−56.45 → −60)。 2026-12-16 ユーザー指示「F管3の水平の芯線をy=-50ぐらいにして並走する1番管との表面距離を2mm程度」: C 字の終わりの y −44.35 → −56.45(ベルを Y −35 にして 1番管と −10.1 重なっていた。1番管との表面距離 x 0 で 2.02、x 62.5 で 2.22。−50 では −4.5)。 f_tube_3: 1番管から離れる x、C 字の終わり、H。2026-12-16 ユーザー指示(F 管の全長): 離れる x −32.169 → −45(C 字の x の最小 −67.5 → −74.4、最小曲げ半径 44.4 → 36.3)。F 管 3B 365.253 → 395.5
F3_C2_H = (64.0, 64.0)  # 2026-12-16 ユーザー指示「F管3の+X側の張り出しを2mm程度減らしましょう」: 66 → 64(x の最大 124.37 → 122.50、最小曲げ半径 25.9 → 25.3)。 f_tube_3: 第 1 へ向かう U 字の Bézier の、端から 1 つ目・2 つ目の制御点までの長さ(左右対称)。2026-12-13 ユーザー指示「B♭ 管 1 との隙間を確保するために曲率を大きく」「対称形は保つ」: 右端 x 120〜125.5 で B♭ 管 1 との隙間が大きい (66, 66)(2 つの制御点が重なる): 右端 x 124.4、最小曲げ半径 23.6、隙間 B♭ 管 1 1.63・2 番管 1.45・1 番管 2.08・F 管 4 1.24。前は (39, 78)(h 39 の対称、B♭ 管 1 −0.92・2 番管 −0.50)、その前 (27, 54)/(49, 98) の非対称
SLIDE_GAP, SLIDE_FERRULE_L, SLIDE_FERRULE_ON_BOW, SLIDE_PITCH = 1.0, 10.0, 4.0, 38.0  # v1_bb_slide: d = 0 での中管と L 字の管の先の隙間、桂の長さ(片側飾り線)、桂の頭管側、頭管のピッチ(35 → 38、2026-12-13: B♭ 管 1 の曲げ半径のため)


def v3_left_knuckle_end(level: int = 1):
    """第 3 の左(+Y へ曲げた、ケースの座標の 45° の)枝管の先の端(ワールド)。level 1 = B♭ 管の階(Z 34)。"""
    import valve_row as VR
    from knuckle import D1, L2
    from valve_case import SPACING, Z_LOW

    c = D1 / math.sqrt(2)
    z = Z_LOW + (level - 1) * SPACING
    return (VR.VALVES["valve3"] - c, c + L2, VR.Z_TOP - z)


def v4_port(no: int):
    """第 4 の口 no の、表示用の枝管の先の点と向き(ワールド)。"""
    import valve4 as V4
    import valve_layout as L

    a = math.radians(L.V4_ROT + V4.PORTS[L.PORT_NO[no]])
    r = V4.R_OUT + V4.STUB_LEN
    d = (math.cos(a), math.sin(a), 0.0)
    return (L.V4_X + r * d[0], L.V4_Y + r * d[1], L.V4_Z), d


def g2_bezier(s, d0, e, d1, h0, h1):
    """s で向き d0 の直線から、e で向き d1 の直線へ、G2 連続でつなぐ 5 次 Bézier の制御点。"""
    return [s, tuple(s[i] + h0 * d0[i] for i in range(3)), tuple(s[i] + 2 * h0 * d0[i] for i in range(3)),
            tuple(e[i] - 2 * h1 * d1[i] for i in range(3)), tuple(e[i] - h1 * d1[i] for i in range(3)), e]


def _tube(points_and_edges):
    from build123d import Wire

    path = Wire(points_and_edges)
    return pipe(path, OD) - pipe(path, ID), path


def _tube_pieces(edges):
    """辺ごとに掃引した管を並べる(直線は _tube、曲線は _sweep_tube)。長い芯線を 1 本の Wire で掃引しない(遅く、壊れやすい)。"""
    from build123d import Compound, Wire

    return Compound([_tube([e])[0] if e.geom_type.name == "LINE" else _sweep_tube(e) for e in edges]), Wire(edges)


def v4_to_v3_bb():
    from build123d import Bezier, Line

    p0, _ = v4_port(4)
    s = (X_STRAIGHT_END, p0[1], p0[2])
    e0 = v3_left_knuckle_end(1)
    e = (e0[0], e0[1] + END_STRAIGHT, e0[2])
    ctrl = g2_bezier(s, (-1.0, 0.0, 0.0), e, (0.0, -1.0, 0.0), H0, H1)
    return _tube([Line(p0, s), Bezier(*ctrl), Line(e, e0)])


def v4_to_v3_f_plan():
    """F の迂回管の平面の形: 第 4 側の直線の先 s から、1 つの円弧で x = 第 3 の枝管の先の x の線に接して -Y 向きになる。
    円弧の中心 c、半径 r、円弧の終わり p(そこから -Y の直線で第 3 の枝管の先へ)。"""
    p0, d = v4_port(3)
    e0 = v3_left_knuckle_end(2)
    h0 = math.atan2(d[1], d[0])  # 始めの向き(反時計回りに回って 270° へ)
    # 反時計回りの円弧: 位置 = c + r·u(向き − 90°)。始め s = c + r·u(h0 − 90°)、終わり(向き 270°)p = c + r·u(180°) = c − (r, 0)
    ux, uy = math.cos(h0 - math.pi / 2), math.sin(h0 - math.pi / 2)
    # 第 4 側の直線の長さ t: s = p0 + t·d のとき 第 3 側の直線 c_y − e0_y = A + B·t が F1_V3_STRAIGHT になる t
    A = p0[1] - (p0[0] - e0[0]) * uy / (1.0 + ux) - e0[1]
    B = d[1] - d[0] * uy / (1.0 + ux)
    t = (F1_V3_STRAIGHT - A) / B
    if F1_V4_STRAIGHT_MIN is not None:  # 第 4 側の直線の下限(2026-12-17)。曲がり(v4_to_v3_f)は s から始まるので、ここで延ばす
        t = max(t, F1_V4_STRAIGHT_MIN)
    s = tuple(p0[i] + t * d[i] for i in range(3))
    r = (s[0] - e0[0]) / (1.0 + ux)
    c = (s[0] - r * ux, s[1] - r * uy)
    p = (c[0] - r, c[1])
    return p0, s, c, r, h0, p, e0


def v4_to_v3_f(n: int = 80):
    """第 4 の 3 番 → 第 3 の 1 階の左。平面で見て、曲率が 0 → 一定 → 0 の曲がり(F1_PLAN_LEN。2026-12-13 は 1 つの円弧)。
    z は x = F1_Z_HOLD_X まで V4_Z のまま、その先の円弧の間で、両端の傾きと 2 次微分が 0 の 5 次の階段(smoothstep)で第 3 の階へ下がる。"""
    from build123d import Line, Spline

    import numpy as np
    from scipy.optimize import fsolve

    if F1_TOP_Y is not None:  # 2 つの曲がり(2026-12-18)
        p0, s, X, Y, e0, info = f1_top_plan()
        z0, z1 = s[2], e0[2]
        m = len(X)
        i0 = int(np.argmax(X <= F1_Z_HOLD_X)) if (X <= F1_Z_HOLD_X).any() else int(0.95 * (m - 1))
        seg = np.r_[0.0, np.cumsum(np.hypot(np.diff(X), np.diff(Y)))]
        u = np.clip((seg - seg[i0]) / (seg[-1] - seg[i0]), 0.0, 1.0)
        Z = z0 + (z1 - z0) * u**3 * (10 - 15 * u + 6 * u**2)
        idx = np.unique(np.r_[np.linspace(0, m - 1, n + 1).round().astype(int)])
        pts = [(float(X[i]), float(Y[i]), float(Z[i])) for i in idx]
        pts[-1] = (float(e0[0]), float(Y[-1]), z1)
        h0 = math.atan2(s[1] - p0[1], s[0] - p0[0])
        Lc = seg[-1]
        arc = Spline(*pts, tangents=((math.cos(h0), math.sin(h0), 0.0), (0.0, -1.0, 0.0)), tangent_scalars=(Lc / n, Lc / n))
        print(f"F tube 1 (top y {F1_TOP_Y:.3f}): turn 1 R {info['R1']:.3f} ({info['L1']:.3f}), top {tuple(round(v, 3) for v in info['top'])}, "
              f"turn 2 R {info['R2']:.3f} ({info['L2']:.3f}), end {tuple(round(v, 3) for v in info['end'])}, V3 straight {info['v3_straight']:.3f}; "
              f"z held to x {F1_Z_HOLD_X:g}")
        return _tube([Line(p0, s), arc, Line(pts[-1], e0)])
    p0, s, c, r, h0, p, e0 = v4_to_v3_f_plan()
    z0, z1 = s[2], e0[2]
    turn = (3 * math.pi / 2 - h0) % (2 * math.pi)  # 回る角(150°)
    pe = (e0[0], e0[1] + F1_V3_STRAIGHT)  # 曲がりの終わり(そこから -Y の直線で第 3 へ)
    L, m = F1_PLAN_LEN, 4001
    sv = np.linspace(0.0, L, m)

    def plan(q):  # 曲率 kc、増える長さ a1、減る長さ a2 → 平面の点と向き
        kc, a1, a2 = q
        k = kc * np.minimum(1.0, np.minimum(sv / a1, (L - sv) / a2))
        th = h0 + np.concatenate([[0.0], np.cumsum((k[1:] + k[:-1]) / 2 * (L / (m - 1)))])
        x = s[0] + np.concatenate([[0.0], np.cumsum((np.cos(th[1:]) + np.cos(th[:-1])) / 2 * (L / (m - 1)))])
        y = s[1] + np.concatenate([[0.0], np.cumsum((np.sin(th[1:]) + np.sin(th[:-1])) / 2 * (L / (m - 1)))])
        return x, y, th

    def eqs(q):
        x, y, th = plan(q)
        return [th[-1] - h0 - turn, x[-1] - pe[0], y[-1] - pe[1]]

    q, _, ok, msg = fsolve(eqs, [turn / L * 1.3, 0.2 * L, 0.2 * L], full_output=True)
    if ok != 1 or max(abs(v) for v in eqs(q)) > 1e-6:
        raise RuntimeError(f"F 管 1 の曲がりが解けない(F1_PLAN_LEN = {L}): {msg}")
    X, Y, _ = plan(q)
    # x = F1_Z_HOLD_X になる長さの割合 t0(x は曲がりに沿って減る)。そこまで Z は z0
    i0 = int(np.argmax(X <= F1_Z_HOLD_X)) if (X <= F1_Z_HOLD_X).any() else int(0.95 * (m - 1))
    t0 = min(i0 / (m - 1), 0.95)
    pts = []
    for k in range(n + 1):
        t = k / n
        i = round(t * (m - 1))
        u = max(0.0, (t - t0) / (1.0 - t0))
        w = u**3 * (10 - 15 * u + 6 * u**2)
        pts.append((float(X[i]), float(Y[i]), z0 + (z1 - z0) * w))
    pts[-1] = (pe[0], pe[1], z1)
    d0 = (math.cos(h0), math.sin(h0), 0.0)
    arc = Spline(*pts, tangents=(d0, (0.0, -1.0, 0.0)), tangent_scalars=(L / n, L / n))  # 端の接線の大きさを点の間隔にそろえる
    return _tube([Line(p0, s), arc, Line(pts[-1], e0)])


F1_TOP_Y = 98.096 - 10.0  # F 管 1 の芯線の y の最大(2026-12-18 ユーザー指示「親指を入れる空間を作るため、F管1のY張り出しを10mm下げます」: 前の形の 98.096 から 10 下げる)。None = 前の形(F1_PLAN_LEN の 1 つの曲がり)
F1_TOP_RAMP = 10.0  # 2 つの曲がりの両端の、曲率が 0 から直線的に増える(減る)長さ


def _ramp_turn(x0, y0, h, turn, kc, a, n=4001):
    """(x0, y0) から向き h で、ランプ a・曲率 kc の円弧・ランプ a で turn だけ反時計回りに回る平面の曲線の点列(x, y)と全長。"""
    import numpy as np

    Lt = turn / kc + a
    sl = np.linspace(0, Lt, n)
    ds = sl[1]
    k = kc * np.minimum(1.0, np.minimum(sl / a, (Lt - sl) / a)) if a > 0 else np.full_like(sl, kc)
    th = h + np.concatenate([[0.0], np.cumsum((k[1:] + k[:-1]) / 2 * ds)])
    x = x0 + np.concatenate([[0.0], np.cumsum((np.cos(th[1:]) + np.cos(th[:-1])) / 2 * ds)])
    y = y0 + np.concatenate([[0.0], np.cumsum((np.sin(th[1:]) + np.sin(th[:-1])) / 2 * ds)])
    return x, y, Lt


def f1_top_plan():
    """F 管 1 の平面の形(F1_TOP_Y のとき、2026-12-18 ユーザー指示「一旦V3側に繋ぐ部分を忘れて、V4から平面内で曲がる芯線だけを考えてYを下げてはどうか?」
    「うまくできたらV3側とつないで。Z方向の曲率がある程度大きくなるのは仕方がない」):
    第 4 側の直線(F1_V4_STRAIGHT_MIN)の先 s から、曲がり 1(120° → 180°、頂点の y = F1_TOP_Y)、曲がり 2(180° → 270°、終わりの x = 第 3 の枝管の先の x)、
    そこから −Y の直線で第 3 へ。どちらの曲がりも曲率 0 → 一定 → 0(ランプ F1_TOP_RAMP、G2)。曲がり 2 の始まりは頂点(間の直線なし)。
    戻り値: (p0, s, 点列 x, y(s → 曲がり 2 の終わり), e0, 情報)。"""
    import numpy as np
    from scipy.optimize import brentq

    p0, s, c, r, h0, p, e0 = v4_to_v3_f_plan()
    a = F1_TOP_RAMP
    up = lambda t, kc: _ramp_turn(t[0], t[1], t[2], t[3], kc, a)  # noqa: E731
    k1 = brentq(lambda kc: up((s[0], s[1], h0, math.pi - h0), kc)[1][-1] - F1_TOP_Y, 0.002, (math.pi - h0) / a * 0.99999)
    x1, y1, L1 = up((s[0], s[1], h0, math.pi - h0), k1)
    k2 = brentq(lambda kc: up((x1[-1], y1[-1], math.pi, math.pi / 2), kc)[0][-1] - e0[0], 0.002, math.pi / 2 / a * 0.99999)
    x2, y2, L2 = up((x1[-1], y1[-1], math.pi, math.pi / 2), k2)
    x2[-1] = e0[0]
    info = {"R1": 1 / k1, "L1": L1, "R2": 1 / k2, "L2": L2, "top": (float(x1[-1]), float(y1[-1])), "end": (float(x2[-1]), float(y2[-1])),
            "v3_straight": float(y2[-1] - e0[1])}
    return p0, s, np.r_[x1, x2[1:]], np.r_[y1, y2[1:]], e0, info


def v1_bb_out_elbow():
    from build123d import Line, ThreePointArc

    import valve_layout as L
    import valve_row as VR

    (x, y, z), _ = L.knuckle_end(VR.VALVES["valve1"], "knuckle_L1_135")  # +X 向き
    a = (x + ELBOW_STRAIGHT, y, z)
    c = (a[0], y - ELBOW_R)  # 円弧の中心
    m = (c[0] + ELBOW_R / math.sqrt(2), c[1] + ELBOW_R / math.sqrt(2), z)
    b = (c[0] + ELBOW_R, c[1], z)
    e = (b[0], b[1] - ELBOW_STRAIGHT, z)
    return _tube([Line((x, y, z), a), ThreePointArc(a, m, b), Line(b, e)])


def v1_bb_outer():
    """第 1 の B♭ 右の L 字の管の先(-Y 向き)に被せる外管(cad/tubes の outer_tube、外径 13.6 / 内径 12.8、つば付き)。
    差し込み OUTER_INSERT = 4、全長 OUTER_LEN = 40(2026-12-13 ユーザー指示)。model202611 の抜差(bb_slide.py)と同じく、つばは管の先の側(-Y)。"""
    from build123d import Pos, Rot

    sys.path.insert(0, str(ROOT / "cad/tubes/ocp"))
    from outer_tube import outer_tube

    _, path = v1_bb_out_elbow()
    e = path.end_point()
    y_c = e.Y + OUTER_INSERT - OUTER_LEN  # つばの面
    return Pos(e.X, y_c, e.Z) * Rot(-90, 0, 0) * outer_tube(OUTER_LEN)  # Z → +Y(つばが y_c)


def v1_bb_slide() -> dict:
    """第 1 の B♭ 右の抜差(2026-12-13 ユーザー指示)。model202611 の抜差(cad/valves/ocp/bb_slide.py)と同じ組み方:
    外管(L 字の管の先に差し込み OUTER_INSERT、全長 OUTER_LEN、つばは -Y の先)、中管(外管のつば側から入り、d = 0 で L 字の管の先と
    SLIDE_GAP 離れる)、桂(片側飾り線の L10。頭管側 4・中管側 6、飾り線は頭管側)、頭管 u_bow(38)(+X 側へ折り返す。最初は 35)。
    中管の長さ = 外管の長さ − 差し込み − 隙間 + 桂の中管側 = 40 − 4 − 1 + 6 = 41。
    戻り値: 名前 → 形(外管・桂は作るが、表示はしない(2026-12-13 ユーザー指示: モデルが見にくい))。"""
    from build123d import Pos, Rot

    sys.path.insert(0, str(ROOT / "cad/tubes/ocp"))
    sys.path.insert(0, str(ROOT / "cad/bows/ocp"))
    from ferrule import ferrule
    from inner_tube import inner_tube
    from ubows import u_bow

    _, path = v1_bb_out_elbow()
    e = path.end_point()
    inner_len = BB_SLIDE_INNER_LEN  # 2026-12-14: 41(= 外管 40 − 差し込み 4 − 隙間 1 + 桂の中管側 6)→ 20。外管は表示しないので長さは直していない
    y_b = e.Y - SLIDE_GAP - inner_len  # 頭管の直管の端面(継ぎ目)
    bow, _ = u_bow(SLIDE_PITCH)  # 脚は x = ±P/2、+Y へ
    return {
        "outer": v1_bb_outer(),
        "inner": Pos(e.X, y_b, e.Z) * Rot(-90, 0, 0) * inner_tube(inner_len),  # y_b → y_b + inner_len
        "inner2": Pos(e.X + SLIDE_PITCH, y_b, e.Z) * Rot(-90, 0, 0) * inner_tube(inner_len + BB_SLIDE_INNER2_EXTRA),  # もう 1 本の脚(2026-12-13 ユーザー指示)
        "ferrule": Pos(e.X, y_b - SLIDE_FERRULE_ON_BOW, e.Z) * Rot(-90, 0, 0) * ferrule(int(SLIDE_FERRULE_L)),
        "bow": Pos(e.X + SLIDE_PITCH / 2, y_b, e.Z) * Rot(180, 0, 0) * bow,  # 脚を -Y へ、+X 側へ折り返す
    }


def bb_tube_1():
    """B♭ 管 1(2026-12-13 ユーザー指示の呼び名): B♭ 抜差頭のもう 1 本の脚の中管の先から、第 4 の 1 番の口(B♭ 迂回からの回収口、+X 向き)へ。
    抜差側の端は B♭ 管 2 の先と同じ(中管の端から SLIDE_GAP、+Y 向き)。抜差側の直線 BB1_STRAIGHT_SLIDE(z の変位の始まりを遅らせる)、
    第 4 側の直線 BB1_STRAIGHT、間は G2 の 5 次 Bézier。平面で見て +X 側へ張り出さない(芯線の x ≤ 抜差側の端の x)条件で、
    最小曲げ半径が最大の制御点の間隔(0.25 刻み)。2026-12-13: ピッチ 35 では 6.94 と小さすぎたので、抜差頭のピッチを 38 にした(9.57)。
    (平面で直線 + 円弧にして z を階段にする案は、つなぎ目で 3.27 になったのでやめた)"""
    from build123d import Bezier, Line

    _, path = v1_bb_out_elbow()
    e2 = path.end_point()
    p0 = (e2.X + SLIDE_PITCH, e2.Y + BB_SLIDE_INNER2_EXTRA, e2.Z)  # 抜差側の端(+Y 向き。中管 inner2 を伸ばした分 +Y)
    s = (p0[0], p0[1] + BB1_STRAIGHT_SLIDE, p0[2])
    q0, d = v4_port(1)
    e = tuple(q0[i] + BB1_STRAIGHT * d[i] for i in range(3))
    ctrl = g2_bezier(s, (0.0, 1.0, 0.0), e, tuple(-c for c in d), BB1_H0, BB1_H1)
    return _tube([Line(p0, s), Bezier(*ctrl), Line(e, q0)])


def branch2():
    """2番管(2026-12-13 ユーザー指示): 1番管の細端と、第 4 の 2 番(ベルへの出口)の枝管の端をつなぐ U 字。両端とも x = V4_X + 18 で +X 向き。
    もとは平面の中の U 字: 2 つの端と X 軸を含む平面に、model202611 の U 字の頭管と同じ u_bow(ピッチ = 2 つの端の距離、
    X 方向の直線 5 = ubows.LEG)を置いた。そのうえで F 管 4(f_tube_2)を避けるよう、中間部をワールドの +Z へ BRANCH2_LIFT 持ち上げる
    (今は 6.5、台形 BRANCH2_T: X 方向から見て主管の中管の延長と隙間 3.1、F 管 4 と 0.43、最小曲げ半径 19.2。以下は最初の 15 のときの記録)
    (2026-12-13 ユーザー指示: 隙間 0.2 以上)。持ち上げ量は、両端の直線の間の芯線の長さの割合 t に対して
    LIFT·g(2t)·g(2(1 − t))、g は 7 次の smootherstep(両端で 3 階微分まで 0、直線と G2 以上でつながる)。
    0.5 刻みで探した: 14.5 では足りず、15 で隙間 0.5、最小曲げ半径 27(平らなときは 32)。sin⁴ の山は 16 で 0.36・23、
    傾斜を短くすると(割合 0.4・0.3)15 で 21・14。
    内径は 1番管のメンズールのつづきのテーパ(1番管の端 ⌀12.569 → 2番管に入って 98.7 で ⌀12、その先 ⌀12)、板厚 0.4。戻り値: (形, 情報)。"""
    import numpy as np
    from build123d import Line, Location, Plane, Spline

    import valve_layout as L

    sys.path.insert(0, str(ROOT / "cad/bows/ocp"))
    from ubows import LEG, u_bow

    a, _ = L.branch1_end()
    b, _ = L.v4_planar_knuckle_end(2)
    a, b = np.array(a), np.array(b)
    w = (b - a) / np.linalg.norm(b - a)  # u_bow の局所 +X(左の脚 → 右の脚)
    n = np.cross(w, [1.0, 0.0, 0.0])  # 局所 +Z。局所 +Y = n × w = ワールド +X
    pitch = float(np.linalg.norm(b - a))
    _, info = u_bow(pitch, *_b2_bow(pitch), with_solid=False)
    from ubows import _UB

    wire = Location(Plane(origin=tuple((a + b) / 2), x_dir=tuple(w), z_dir=tuple(n))) * _UB[(pitch, *_b2_bow(pitch))][0]
    path_edges = list(wire.edges())  # 平面の U 字: u_bow の芯線そのまま(BRANCH2_LIFT = 0 のとき)
    if BRANCH2_RECT is not None:  # 四角い U 字(2026-12-17)
        path_edges = _branch2_rect(a, b)
    elif BRANCH2_Y_DOWN is not None or BRANCH2_DIP is not None:  # 谷(BRANCH2_DIP)も芯線の表示(branch2_centerline)と同じ道筋で(2026-12-17)
        path_edges = _branch2_flat_then_down(a, b, pitch, LEG)
    if BRANCH2_LIFT:
        path_edges = _b2_lift_edges(wire, a, b)
    # 内径は 1番管のメンズールのつづき(2026-12-13 ユーザー指示: テーパを掛ける。model202611 の branch12.py と同じ)。
    # L = ベルの芯線 + 1番管 + 2番管の始点からの長さ、⌀12 になる X_END より先は ⌀12。板厚はベルと同じ。辺ごとに掃引してつなぐ
    import bell03_surface as BS
    from build123d import Wire
    from claude_cad.vss import variable_pipe_wall
    from make_mensur import X_END, diameter

    import bell_place as BP

    path = Wire(path_edges)
    l_start = BS.centerline().length + L.branch1_wire().length
    pieces, s_at, ds = [], 0.0, []
    for e in path_edges:
        ss = np.linspace(0.0, e.length, 101)
        dd = diameter(np.minimum(l_start + s_at + ss, X_END))
        if e.geom_type.name == "LINE":
            w, _ = variable_pipe_wall(Wire([e]), ss, dd, BP.WALL, method="sweep")
        else:  # 芯線は 41 点・scale=False のスプライン(_branch2_flat_then_down)。241 点では法則の掃引(MakePipeShell)が失敗し、
            # 41 点で引き直したもの(scale=True)は端にループ(最小曲げ半径 4.0)ができて歪んでいた(2026-12-13)。
            # 通らなければ、芯線に垂直な円のロフト(継ぎ目がねじれて線がうねって見える)
            # 曲がりの始まりは直線と G2 で曲率 0 なので、補正フレネは向きが決まらず失敗する。離散的なフレームで掃引する(2026-12-13)
            # 肉厚は、外径(内径 + 2·板厚)と内径の詰まった管の差(variable_pipe_wall の外面の掃引は、このフレームで形が壊れた。
            # テーパは 0.6 ほどなので、法線方向と径方向の厚みの差は無視できる)
            from claude_cad.vss import variable_pipe_law

            try:
                so, _ = variable_pipe_law(Wire([e]), ss, dd + 2 * BP.WALL, binormal="discrete", solid=True)
                si, _ = variable_pipe_law(Wire([e]), ss, dd, binormal="discrete", solid=True)
                w = so - si
            except RuntimeError:
                w = _loft_tube(e, ss / e.length, dd, BP.WALL)
        pieces.append(w)
        s_at += e.length
        ds += [float(dd[0]), float(dd[-1])]
    from build123d import Compound

    solid = Compound(pieces)  # 和はとらず並べたまま(和は空になったり体積が壊れたりした、2026-12-13)
    return solid, dict(info, pitch=pitch, a=a.tolist(), b=b.tolist(), lift=BRANCH2_LIFT, path=path, d_start=ds[0], d_end=ds[-1],
                       l_start=l_start, l_d12=X_END - l_start)


def _branch2_rect(a, b):
    """2番管の四角っぽい U 字(BRANCH2_RECT、F 管 3A の U と同じ作り方。2026-12-17 ユーザー指示「Zから見た時の形状をもう少し四角っぽく」
    「F管3Aのイメージです」): 両端の直線(長さ ubows.LEG、+X 向き)の先を、平面で 5 次 Bézier(端から +X へ h の点に制御点を 2 つずつ、
    端の曲率 0 で G2)でつなぐ。h は +X 側の芯線の x が BRANCH2_RECT[0] になる値(Bézier の x の最大は端 + h·30/32)。
    z は BRANCH2_DIP(y に沿った谷)、なければ a → b を 7 次 smootherstep で。戻り値: 辺のリスト。"""
    import numpy as np
    from build123d import Line

    sys.path.insert(0, str(ROOT / "cad/bows/ocp"))
    from ubows import LEG

    xm = BRANCH2_RECT[0]
    a1, b1 = np.array([a[0] + LEG, a[1]]), np.array([b[0] + LEG, b[1]])
    h = (xm - a1[0]) * 32.0 / 30.0
    ex = np.array([1.0, 0.0])
    cp = np.array([a1, a1 + h * ex, a1 + h * ex, b1 + h * ex, b1 + h * ex, b1])
    t = np.linspace(0.0, 1.0, 4001)
    from math import comb

    plan = np.array([comb(5, i) * (1 - t) ** (5 - i) * t**i for i in range(6)]).T @ cp
    ys = plan[:, 1]

    def g7(x):
        x = np.clip(x, 0.0, 1.0)
        return x**4 * (35 - 84 * x + 70 * x**2 - 20 * x**3)

    if BRANCH2_DIP is None:
        z = a[2] + (b[2] - a[2]) * g7((ys - a[1]) / (b[1] - a[1]))
    else:
        y_a, y_m, y_b, z_m = BRANCH2_DIP
        z = np.where(ys < y_m, a[2] + (z_m - a[2]) * g7((ys - y_a) / (y_m - y_a)), z_m + (b[2] - z_m) * g7((ys - y_m) / (y_b - y_m)))
    P = np.c_[plan, z]
    sl = np.r_[0.0, np.cumsum(np.linalg.norm(np.diff(P, axis=0), axis=1))]
    idx = np.unique(np.searchsorted(sl, np.linspace(0.0, sl[-1], 41)).clip(0, len(P) - 1))  # 41 点(2番管の掃引が通る点数、2026-12-13)
    tp = lambda v: tuple(float(x_) for x_ in v)  # noqa: E731
    from build123d import Edge

    mid = Edge.make_spline([tp(P[i]) for i in idx], tangents=[(1.0, 0.0, 0.0), (-1.0, 0.0, 0.0)], scale=False)
    return [Line(tp(a), tp(P[0])), mid, Line(tp(P[-1]), tp(b))]


def branch2_end_lines():
    """2番管の芯線の両端の直線(長さ ubows.LEG、+X 向き)だけ(2026-12-17 ユーザー指示「2番管は両端の直線を除いて一旦消す」)。"""
    from build123d import Line

    import valve_layout as L

    sys.path.insert(0, str(ROOT / "cad/bows/ocp"))
    from ubows import LEG

    a, _ = L.branch1_end()
    b, _ = L.v4_planar_knuckle_end(2)
    return [Line(a, (a[0] + LEG, a[1], a[2])), Line(b, (b[0] + LEG, b[1], b[2]))]


def branch2_centerline():
    """2番管の芯線だけ(管を作らないので速い。2026-12-17 ユーザー指示「2番管の芯線だけをまず表示。それで設計をしていきます」)。"""
    import numpy as np
    from build123d import Wire

    import valve_layout as L

    sys.path.insert(0, str(ROOT / "cad/bows/ocp"))
    from ubows import LEG

    a, _ = L.branch1_end()
    b, _ = L.v4_planar_knuckle_end(2)
    a, b = np.array(a), np.array(b)
    pitch = float(np.linalg.norm(b - a))
    if BRANCH2_RECT is not None:
        return Wire(_branch2_rect(a, b))
    if BRANCH2_Y_DOWN is None and BRANCH2_DIP is None:  # 平面の U 字(2 つの端と X 方向を含む平面の u_bow)
        from build123d import Location, Plane

        from ubows import _UB, u_bow

        w = (b - a) / pitch
        n = np.cross(w, [1.0, 0.0, 0.0])
        u_bow(pitch, *_b2_bow(pitch), with_solid=False)
        wire = Location(Plane(origin=tuple((a + b) / 2), x_dir=tuple(w), z_dir=tuple(n))) * _UB[(pitch, *_b2_bow(pitch))][0]
        if BRANCH2_LIFT:  # 中間部を Z へ動かす(branch2() と同じ)
            return Wire(_b2_lift_edges(wire, a, b))
        return wire
    return Wire(_branch2_flat_then_down(a, b, pitch, LEG))


def _b2_lift_edges(wire, a, b):
    """平面の U 字(wire)の中間部をワールドの Z へ BRANCH2_LIFT 動かした芯線の辺(直線・スプライン・直線)。
    両端の直線(ubows.LEG)の間の芯線の長さの割合 t に対して LIFT·g((t − t1)/rr)·g((t2 − t)/rr)、g は 7 次 smootherstep(両端で 3 階微分まで 0)。"""
    import numpy as np
    from build123d import Line, Spline

    sys.path.insert(0, str(ROOT / "cad/bows/ocp"))
    from ubows import LEG

    m = 3000
    X = np.array([tuple(wire.position_at(k / m)) for k in range(m + 1)])
    sl = np.r_[0.0, np.cumsum(np.linalg.norm(np.diff(X, axis=0), axis=1))]
    t = (sl - LEG) / (sl[-1] - 2 * LEG)

    def g(x):
        x = np.clip(x, 0.0, 1.0)
        return x**4 * (35 - 84 * x + 70 * x**2 - 20 * x**3)

    t1, t2, rr = BRANCH2_T
    X[:, 2] += BRANCH2_LIFT * g((t - t1) / rr) * g((t2 - t) / rr)
    a1, b1 = a + [LEG, 0, 0], b + [LEG, 0, 0]
    idx = np.searchsorted(sl, np.linspace(LEG, sl[-1] - LEG, 121))
    pts = [tuple(a1)] + [tuple(X[k]) for k in idx[1:-1]] + [tuple(b1)]
    return [Line(tuple(a), tuple(a1)), Spline(*pts, tangents=[(1.0, 0.0, 0.0), (-1.0, 0.0, 0.0)]), Line(tuple(b1), tuple(b))]


def _b2_bow(p):
    """2番管の U の (高さ h, 最小曲げ半径 rmin)。BRANCH2_H_CUT = 0 なら u_bow の標準 (None, None)。
    2026-12-16 ユーザー指示: +X 側の張り出しを 6 減らして全長を短くする → 標準の高さ h_for(p) から BRANCH2_H_CUT 下げ、
    最小曲げ半径の下限を BRANCH2_RMIN に(標準の rmin_for(80) = 34.5 のままでは高さが戻る)。"""
    if not BRANCH2_H_CUT:
        return None, None
    from ubows import h_for

    return float(h_for(p) - BRANCH2_H_CUT), BRANCH2_RMIN


def _branch2_flat_then_down(a, b, pitch, leg):
    """2番管の芯線(2026-12-13 ユーザー指示): 平面図は u_bow(ピッチ = 2 つの端の XY の距離)の U 字。1番管の端の Z の水平面を、
    芯線の y が BRANCH2_Y_DOWN(F 管 4 の第 4 側の直線の芯線の y のあたり)に来るまで保ち、そこから第 4 の 2 番の端の直線の始点まで
    7 次 smootherstep で Z を下げる(両端で 3 階微分まで 0、水平と G2 以上)。末端の直線は第 4 の 2 番の高さ。
    点を通すスプラインは使わない(曲率が波打った、2026-12-13): u_bow の曲がりの B スプライン(5 次、制御点 10)を 7 次に上げ、
    下げ始めのパラメータ u_c に重複度 4 の節点を入れ(C3)、z(u) = z_a + (z_b − z_a)·g((u − u_c)/(1 − u_c)) をその空間で表す
    (区間ごとに 7 次の多項式なのでぴったり表せる。z の制御点は最小二乗で求める)。"""
    import numpy as np
    from build123d import Edge, Line, Location, Plane
    from OCP.BRep import BRep_Tool
    from OCP.gp import gp_Pnt
    from scipy.interpolate import BSpline

    from ubows import _UB, u_bow

    pa, pb = np.array([a[0], a[1], 0.0]), np.array([b[0], b[1], 0.0])
    w = (pb - pa) / np.linalg.norm(pb - pa)
    pl = Plane(origin=tuple((pa + pb) / 2), x_dir=tuple(w), z_dir=(0.0, 0.0, -1.0 if w[1] > 0 else 1.0))  # 局所 +Y = ワールド +X
    p2 = float(np.linalg.norm(pb - pa))
    u_bow(p2, *_b2_bow(p2), with_solid=False)
    bend = (Location(pl) * _UB[(p2, *_b2_bow(p2))][0]).edges()[1]
    c = BRep_Tool.Curve_s(bend.wrapped, 0.0, 0.0).Copy()
    p0 = c.Value(c.FirstParameter())
    if np.hypot(p0.X() - a[0] - leg, p0.Y() - a[1]) > 1e-3:
        c.Reverse()
    u0, u1 = c.FirstParameter(), c.LastParameter()
    us = np.linspace(u0, u1, 4001)
    ys = np.array([c.Value(u).Y() for u in us])
    def g7(x):
        x = np.clip(x, 0.0, 1.0)
        return x**4 * (35 - 84 * x + 70 * x**2 - 20 * x**3)

    c.IncreaseDegree(7)
    if BRANCH2_DIP is None:
        uc = float(us[int(np.argmax(ys >= BRANCH2_Y_DOWN))])
        c.InsertKnot(uc, 4)
        z = a[2] + (b[2] - a[2]) * g7((us - uc) / (u1 - uc))
    else:  # 2026-12-16: y_a から下げ始め、y_m で z_m(いちばん低い)、そこから y_b までに第 4 の 2 番の高さへ(F 管 3A の上・F 管 4 の下を通す)
        y_a, y_m, y_b, z_m = BRANCH2_DIP
        ua, um, ub = (float(us[int(np.argmax(ys >= yv))]) if (ys >= yv).any() else float(us[-1]) for yv in (y_a, y_m, y_b))
        for uk in (ua, um, ub):
            if u0 < uk < u1:
                c.InsertKnot(uk, 4)
        z = np.where(us < um, a[2] + (z_m - a[2]) * g7((us - ua) / (um - ua)), z_m + (b[2] - z_m) * g7((us - um) / (ub - um)))
    kn = np.repeat([c.Knot(i) for i in range(1, c.NbKnots() + 1)], [c.Multiplicity(i) for i in range(1, c.NbKnots() + 1)])
    A = BSpline.design_matrix(np.clip(us, kn[0], kn[-1]), kn, 7).toarray()
    zp, *_ = np.linalg.lstsq(A, z, rcond=None)
    for i in range(1, c.NbPoles() + 1):
        q = c.Pole(i)
        c.SetPole(i, gp_Pnt(q.X(), q.Y(), float(zp[i - 1])))
    from OCP.BRepBuilderAPI import BRepBuilderAPI_MakeEdge

    mid = Edge(BRepBuilderAPI_MakeEdge(c).Edge())
    tp = lambda v: tuple(float(x_) for x_ in v)  # noqa: E731
    e0, e1 = mid.position_at(0.0), mid.position_at(1.0)
    return [Line(tp(a), tp((e0.X, e0.Y, e0.Z))), mid, Line(tp((e1.X, e1.Y, e1.Z)), tp(b))]


def _sweep_tube(e):
    """辺 e 1 本に沿って外径 OD・内径 ID の円を掃引した管(MakePipeShell、補正フレネ)。長い芯線を 1 本の Wire のまま
    MakePipe(DiscreteTrihedron)で掃引すると遅く形も不正だったが、辺ごとに分ければ 0.1 秒で正しい(2026-12-13)。
    ロフトは断面の円の継ぎ目がねじれて、継ぎ目の線が増えてうねって見えたのでやめた。"""
    from build123d import Circle, Plane, Solid, Wire
    from OCP.BRepOffsetAPI import BRepOffsetAPI_MakePipeShell

    def one(d):
        w = (Plane(origin=e.position_at(0.0), z_dir=e.tangent_at(0.0)) * Circle(d / 2)).wire()
        for frenet in (False, True):  # 補正フレネ、だめならフレネ
            m = BRepOffsetAPI_MakePipeShell(Wire([e]).wrapped)
            m.SetMode(frenet)
            m.Add(w.wrapped)
            m.Build()
            if m.IsDone() and m.MakeSolid():
                return Solid.cast(m.Shape())
        print(f"_sweep_tube: MakePipeShell failed on {e.geom_type.name} L{e.length:.1f}")
        raise RuntimeError("MakePipeShell failed")

    return one(OD) - one(ID)


def _loft_tube(e, fr, dd, wall):
    """辺 e に沿って、長さの割合 fr の点で芯線に垂直な円(内径 dd、外径 dd + 2·wall)をロフトでつないだ管。"""
    from build123d import Circle, Plane, Solid, Wire

    def loft(extra):
        ws = [Wire((Plane(origin=e.position_at(f), z_dir=e.tangent_at(f)) * Circle(d / 2 + extra)).edges()) for f, d in zip(fr, dd)]
        return Solid.make_loft(ws)

    return loft(wall) - loft(0.0)


def main_aux_tube():
    """主管補助管(2026-12-13 ユーザー指示): 第 4 の 5 番(吹込管から)のねじった枝管の先から、主管抜差の中管(slides.SLIDES["main_slide"] の
    1 本目、y −10)の −X 側の端へ。両端に直線 MAIN_AUX_STRAIGHT = 5(5 番側は枝管の軸の向き、中管側は +X)、中管の端と MAIN_AUX_GAP = 1 離す。
    間は G2 の 5 次 Bézier(MAIN_AUX_H0・H1 は 0.5 刻みで探した値)。"""
    import numpy as np
    from build123d import Bezier, Line

    import bow_plane as BPL
    import slides
    import valve_layout as L

    e, d = L.v4_bent_knuckle_end(5)
    s = tuple(e[i] + MAIN_AUX_STRAIGHT * d[i] for i in range(3))
    (y1, _), x_head, sgn = slides.SLIDES["main_slide"]
    x_open = slides.open_x("main_slide", 1)  # 中管の頭と反対の端(+X 側)
    z1 = BPL.A * y1 + BPL.B
    q = (x_open - sgn * MAIN_AUX_GAP, y1, z1)  # 管の端
    din = (float(sgn), 0.0, 0.0)  # 中管へ入る向き(−X)
    ee = tuple(q[i] - MAIN_AUX_STRAIGHT * din[i] for i in range(3))
    ctrl = g2_bezier(s, tuple(np.array(d) / np.linalg.norm(d)), ee, din, MAIN_AUX_H0, MAIN_AUX_H1)
    return _tube([Line(e, s), Bezier(*ctrl), Line(ee, q)])


def f_tube_2():
    """F 管 2(2026-12-13 ユーザー指示): 第 4 の 6 番(F 迂回への出口)の枝管の端から、F 管抜差の中管 2(slides.SLIDES["f_slide"] の 2 本目、−Y 側、y −121.89。最初は 1 本目へつないでいた)の
    +X 側の端へ、Z 方向に変位のある U 字。ベル平面に収まる区間を大きめに: ベルの曲げ内側の円(半径 137.5)を内側へ F2_OFFSET = 6.4 + 3.6
    ずらした円(半径 127.5、ベル平面の上)の弧を、ワールドの平面の角度 F2_IN から F2_OUT まで通る(時計回り)。
    今は 10° → −10°(F2_DIP = 0)の平面図に、高さを付け直している(F4_FLAT_TO_Y、_f4_flat: y −10 まで z 47、そこから中管の高さへ)。経過: 10° → −30° → 10° → −10° → −5° → −10° → 10° → −10°(2026-12-13。−5° のときは X 方向から見て 2 番管を主管の中管の延長に当てないため、入口側の曲線を Z へ F2_DIP = 10 下げ、
    弧を 5° に減らした。入口 10/5/0/−5° と下げ量 0〜12 を 2 番管の持ち上げと一緒に探した。F 管 4 の最小曲げ半径 16.9、2 番管 19.2。B♭ 管 1 と当たったので、ユーザー指示で元に戻した)。
    Z から見て U 字を保つ: 芯線は中管(y −72)より −Y へ出ない(出口 −30° では y −86 まで出ていたので、中管を −68 → −72 に下げ、出口を −10° にした。
    中管 y −68/−72/−76 で出口 −10° → 最小曲げ半径 16.8/20.4/24.2、−15° → 8.0/11.7/15.5)。
    両端に直線 F2_STRAIGHT = 5 以上(6 番側は +X、中管側は −X、中管の端と 1 離す)。直線と円弧の間は 5 次 Bézier で、端の位置・接線・曲率を
    そろえる(G2。円の側は曲率 1/127.5)。入口・出口の角度は、円弧を長くすると曲げ半径が小さくなる兼ね合いで選んだ
    (入口 0/10/20/30° → 最小曲げ半径 40.0/20.1/9.6/4.4)。H は 1 刻みで探した値。"""
    import numpy as np
    from build123d import Bezier, Line, Spline, ThreePointArc

    import bow_plane as BPL
    import slides
    import valve_layout as L
    from make_centerline import RI, geometry

    M = L.bell_matrix()
    R3, T3 = M[:3, :3], M[:3, 3]
    c = np.array(geometry(rot_z=L.BELL_ROT_Z)["c"])
    r = RI - F2_OFFSET_NEW
    k = 1.0 / r

    def circ(world_deg):
        th = math.radians(world_deg - L.BELL_ROT_Z)  # 設計の座標の角度(傾きの分は小さいので無視して角度を決める)
        p = np.r_[c + r * np.array([math.cos(th), math.sin(th)]), 0.0]
        t = np.array([math.sin(th), -math.cos(th), 0.0])  # 時計回り
        n = -np.array([math.cos(th), math.sin(th), 0.0])  # 円の中心へ
        nb = R3[:, 2] if R3[2, 2] > 0 else -R3[:, 2]  # ベル平面の法線(+Z 側)
        return R3 @ p + T3 + F2_PLANE_OFFSET * nb, R3 @ t, R3 @ n

    e6, d0 = L.v4_planar_knuckle_end(6)
    e6, d0 = np.array(e6), np.array(d0)
    s = e6 + F2_STRAIGHT * d0
    (_, y1), x_head, sgn = slides.SLIDES["f_slide"]  # 2 本目(−Y 側)の中管へ(2026-12-13 ユーザー指示。最初は 1 本目へつないでいた)
    x_open = slides.open_x("f_slide", 2)
    q = np.array([x_open - sgn * 1.0, y1, BPL.A * y1 + BPL.B])
    d1 = np.array([float(sgn), 0.0, 0.0])  # 中管へ入る向き(−X)
    e = q - F2_STRAIGHT * d1
    def deg_at_y(yv):  # +X 側の弧で、ワールドの y が yv になる角度(ワールドの平面の角度、二分法)
        lo, hi = -89.0, 89.0
        for _ in range(80):
            mid = (lo + hi) / 2
            lo, hi = (mid, hi) if circ(mid)[0][1] < yv else (lo, mid)
        return (lo + hi) / 2

    a_in, a_out = deg_at_y(F2_ARC_Y[0]), deg_at_y(F2_ARC_Y[1])
    p1, t1, n1 = circ(a_in)
    p2, t2, n2 = circ(a_out)
    pm, _, _ = circ((a_in + a_out) / 2)
    a0, a1 = F2_H_IN
    b0, b1 = F2_H_OUT
    bz1 = [s, s + a0 * d0, s + 2 * a0 * d0, p1 - 2 * a1 * t1 + 1.25 * k * a1 * a1 * n1, p1 - a1 * t1, p1]
    # 入口側の曲線を Z へ F2_DIP 下げる(2026-12-13): Bézier のパラメータ u に対して F2_DIP·g(2u)·g(2(1 − u))、g は 7 次 smootherstep
    # (両端で 3 階微分まで 0 なので、直線・円弧と G2 のまま)。点を取ってスプラインにする
    from math import comb

    def gg(x):
        x = np.clip(x, 0.0, 1.0)
        return x**4 * (35 - 84 * x + 70 * x**2 - 20 * x**3)

    uu = np.linspace(0.0, 1.0, 121)
    bp = np.array([comb(5, i) * (1 - uu) ** (5 - i) * uu**i for i in range(6)]).T @ np.array(bz1)
    bp[:, 2] -= F2_DIP * gg(2 * uu) * gg(2 * (1 - uu))
    bz2 = [p2, p2 + b0 * t2, p2 + 2 * b0 * t2 + 1.25 * k * b0 * b0 * n2, e - 2 * b1 * d1, e - b1 * d1, e]
    tp = lambda v: tuple(float(x) for x in v)  # noqa: E731
    if F2_ENTRY_RISE is not None:  # 平面図は Bézier のまま、高さだけ円弧の接線の延長へ早めに寄せる
        sl = np.r_[0.0, np.cumsum(np.linalg.norm(np.diff(bp, axis=0), axis=1))]
        zl = p1[2] - t1[2] * (sl[-1] - sl)
        w = gg(uu / F2_ENTRY_RISE)
        bp[:, 2] = bp[:, 2] * (1 - w) + zl * w
    entry = Spline(*[tp(v) for v in bp], tangents=[tp(d0), tp(t1)]) if (F2_DIP or F2_ENTRY_RISE is not None) else Bezier(*[tp(v) for v in bz1])
    exit_ = Bezier(*[tp(v) for v in bz2])
    if F4_EXIT_RISE is not None:  # 出口の曲線の高さを早めに中管の高さへ(平面図はそのまま)
        xp = np.array([comb(5, i) * (1 - uu) ** (5 - i) * uu**i for i in range(6)]).T @ np.array(bz2)
        xl = np.r_[0.0, np.cumsum(np.linalg.norm(np.diff(xp, axis=0), axis=1))]
        wq = gg(xl / xl[-1] / F4_EXIT_RISE)
        xp[:, 2] = xp[:, 2] * (1 - wq) + e[2] * wq
        exit_ = Spline(*[tp(v) for v in xp], tangents=[tp(t2), tp(d1)])
    elif F4_EXIT_LIFT:  # 出口の曲線の中間部を +Z へ(平面図はそのまま)
        xp = np.array([comb(5, i) * (1 - uu) ** (5 - i) * uu**i for i in range(6)]).T @ np.array(bz2)
        xl = np.r_[0.0, np.cumsum(np.linalg.norm(np.diff(xp, axis=0), axis=1))]
        tt = xl / xl[-1]
        e1, e2, er = F4_EXIT_T
        xp[:, 2] += F4_EXIT_LIFT * gg((tt - e1) / er) * gg((e2 - tt) / er)
        exit_ = Spline(*[tp(v) for v in xp], tangents=[tp(t2), tp(d1)])
    edges = [Line(tp(e6), tp(s)), entry, ThreePointArc(tp(p1), tp(pm), tp(p2)), exit_, Line(tp(e), tp(q))]
    if F4_PARTS is not None:
        return _tube_pieces(_f4_parts(edges, e6[2], q[2], M))
    if F4_FLAT_TO_Y is None:
        return _tube(edges)
    return _tube(_f4_flat(edges, e6[2], q[2]))


def _f4_parts(edges, z0, z1, M):
    """F 管 4 を部分 A〜E に分けて高さを付け直す(F4_PARTS、2026-12-13 ユーザー指示)。平面図(XY)は edges のまま。
    A: y が F4_PARTS[0] を切るまで z0。B: そこから y = F4_PARTS[1] まで、z0 からベル平面の高さ zp(x, y) へ 7 次 smootherstep で移る。
    C: y = F4_PARTS[2] まではベル平面の上。D: そこから出口の曲線の x = F4_PARTS[3] までで、ベル平面から z1(中管 2 の高さ)へ移る。
    E: 末端の直線の手前まで z1。smootherstep は両端で 3 階微分まで 0 なので、つなぎ目で G2 以上。部分ごとにスプライン(端の接線をそろえる)。"""
    import numpy as np
    from build123d import Edge, Line, Wire

    yA, yB, yC, xD = F4_PARTS
    N, T = M[:3, 2], M[:3, 3]
    w = Wire(edges)
    n = 6000
    X = np.array([tuple(w.position_at(k / n)) for k in range(n + 1)])
    sl = np.r_[0.0, np.cumsum(np.linalg.norm(np.diff(X[:, :2], axis=0), axis=1))]
    zp = T[2] - (N[0] * (X[:, 0] - T[0]) + N[1] * (X[:, 1] - T[1])) / N[2]

    def g(x):
        x = np.clip(x, 0.0, 1.0)
        return x**4 * (35 - 84 * x + 70 * x**2 - 20 * x**3)

    def s_y(yv):
        return sl[int(np.argmax(X[:, 1] < yv))]

    sA = s_y(yA)
    sD = sl[int(np.argmax((X[:, 1] < -100.0) & (X[:, 0] < xD)))]
    if yB is None:  # B〜D をまとめて 1 つの smootherstep(なめらかに上げるだけ)
        X[:, 2] = z0 + (z1 - z0) * g((sl - sA) / (sD - sA))
        sB = sC = None
    else:
        sB, sC = s_y(yB), s_y(yC)
        z = z0 + (zp - z0) * g((sl - sA) / (sB - sA))
        X[:, 2] = z + (z1 - zp) * g((sl - sC) / (sD - sC))
    l0 = np.searchsorted(sl, edges[0].length)
    l1 = np.searchsorted(sl, sl[-1] - edges[-1].length)
    X[: l0 + 1, 2], X[l1:, 2] = z0, z1
    tp = lambda v: tuple(float(x) for x in v)  # noqa: E731
    cuts = [l0] + [int(np.searchsorted(sl, v)) for v in (sA, sB, sC, sD) if v is not None] + [l1]
    tan = [(X[min(k + 1, n)] - X[max(k - 1, 0)]) for k in cuts]
    tan = [t / np.linalg.norm(t) for t in tan]
    out = [Line(tp(X[0]), tp(X[l0]))]
    for (a, b), ta, tb in zip(zip(cuts[:-1], cuts[1:]), tan[:-1], tan[1:]):
        idx = np.unique(np.linspace(a, b, max(int((sl[b] - sl[a]) / 3.0), 6) + 1).astype(int))  # 3 ごと(5 ごとでは B と C のつなぎで曲げ半径 15.7。点が多すぎると掃引が失敗する)
        # scale=False: 接線を単位のまま使う(既定の scale=True では長い区間の端に小さなループができ、曲げ半径 0 になった、2026-12-13)
        out.append(Edge.make_spline([tp(X[k]) for k in idx], tangents=[tp(ta), tp(tb)], scale=False))
    out.append(Line(tp(X[l1]), tp(X[-1])))
    return out


def _f4_flat(edges, z0, z1):
    """F 管 4 の高さの付け方を変える(2026-12-13 ユーザー指示: y = F4_FLAT_TO_Y までは第 4 から出た Z の平面(z0)に留める。
    ベル平面に留める条件は撤回)。平面図(XY)は edges のまま。y が F4_FLAT_TO_Y を切る所(弧長 s_a)までは z0、そこから末端の直線の始点
    (s_b)までを 7 次 smootherstep で z1 へ上げ(両端で 3 階微分まで 0、水平の直線と G2 以上)、末端の直線は z1。点を取ってスプラインにする。"""
    import numpy as np
    from build123d import Line, Spline, Wire

    w = Wire(edges)
    n = 4000
    X = np.array([tuple(w.position_at(k / n)) for k in range(n + 1)])
    sl = np.r_[0.0, np.cumsum(np.linalg.norm(np.diff(X, axis=0), axis=1))]
    l0, l1 = edges[0].length, sl[-1] - edges[-1].length
    i_a = int(np.argmax(X[:, 1] < F4_FLAT_TO_Y))
    s_a, s_b = sl[i_a], l1
    u = np.clip((sl - s_a) / (s_b - s_a), 0.0, 1.0)
    X[:, 2] = z0 + (z1 - z0) * u**4 * (35 - 84 * u + 70 * u**2 - 20 * u**3)
    tp = lambda v: tuple(float(x) for x in v)  # noqa: E731
    p0, p1 = X[np.searchsorted(sl, l0)], X[np.searchsorted(sl, l1)]
    p0[2], p1[2] = z0, z1
    idx = np.searchsorted(sl, np.linspace(l0, l1, 241))[1:-1]
    mid = Spline(tp(p0), *[tp(X[k]) for k in idx], tp(p1), tangents=[tp(edges[0].tangent_at(1.0)), tp(edges[-1].tangent_at(0.0))])
    a0, a1 = edges[0].position_at(0.0), edges[-1].position_at(1.0)
    return [Line(tp((a0.X, a0.Y, z0)), tp(p0)), mid, Line(tp(p1), tp((a1.X, a1.Y, z1)))]


def branch1_inner_offset(gap: float, n: int = 3000):
    """1番管の芯線を、ベル平面の中で 1番管の輪の内側へ(1番管の外半径 + gap + 管の外半径 6.4)ずらした点列(ワールド)と、1番管の芯線の長さ。"""
    import numpy as np

    import valve_layout as L  # 先に(bell03 のパスを足す)

    import bell03_surface as BS  # noqa: I001
    from make_mensur import X_END, diameter

    M = L.bell_matrix()
    R3, T3 = M[:3, :3], M[:3, 3]
    w = L.branch1_wire()
    sl = np.linspace(0.0, w.length, n + 1)
    P = np.array([tuple(w.position_at(k / n)) for k in range(n + 1)]) @ R3.T + T3
    r1 = diameter(np.minimum(BS.centerline().length + sl, X_END)) / 2 + 0.4
    T = np.gradient(P, sl, axis=0)
    T /= np.linalg.norm(T, axis=1)[:, None]
    N = np.cross(R3[:, 2], T)  # ベル平面の中の法線
    if np.mean(np.einsum("ij,ij->i", N, np.array([0.0, -90.0, P[:, 2].mean()]) - P)) < 0:
        N = -N  # 輪の内側へ
    return P + N * (r1 + gap + OD / 2)[:, None], sl


def f_tube_3():
    """F 管 3(2026-12-13 ユーザー指示、まず 1 回転まで): F 管抜差の中管 1(+Y 側、y −72)の +X の端から 1 離して +X へ直線 F3_STRAIGHT、
    Z を下げながら右下(−Y)へ曲がり、1番管の内側に沿って(表面の距離 F3_GAP = 2、ベル平面の中、branch1_inner_offset)−X へ進み、
    左端を回って +X へ戻る(上から見て横にした Q 字、+X を右に見て時計回り。1番管と同じ向き)。出発点の x まで来たところで止める。
    つなぎは G2 の 5 次 Bézier(直線 → 沿う曲線の 1番管の芯線の長さ F3_JOIN_S の点。端の曲率をそろえる)。合流の位置と H は
    1番管との表面の距離 2 以上で最小曲げ半径が最大になるよう探した(s 0/25/50/75/100/125 → 10.1/18.2/25.7/30.9/33.2/34.3。
    沿う曲線そのものの最小曲げ半径は 29.8)。"""
    import numpy as np
    from build123d import Bezier, Line, Spline

    import bow_plane as BPL
    import slides

    (y1, _), x_head, sgn = slides.SLIDES["f_slide"]
    x_open = slides.open_x("f_slide", 1)
    z1 = BPL.A * y1 + BPL.B
    p0 = np.array([x_open - sgn * 1.0, y1, z1])
    d0 = np.array([-float(sgn), 0.0, 0.0])  # +X
    s0 = p0 + F3_STRAIGHT * d0
    Q, sl = branch1_inner_offset(F3_GAP)
    h = sl[1]
    k = int(round(F3_JOIN_S / h))
    e = Q[k]
    t1 = (Q[k + 1] - Q[k - 1]) / (2 * h)
    acc = (Q[k + 1] - 2 * Q[k] + Q[k - 1]) / h**2
    tn = np.linalg.norm(t1)
    tt = t1 / tn
    kv = (acc - np.dot(acc, tt) * tt) / tn**2
    a0, a1 = F3_H
    bz = [s0, s0 + a0 * d0, s0 + 2 * a0 * d0, e - 2 * a1 * tt + 1.25 * a1 * a1 * kv, e - a1 * tt, e]
    tp = lambda v: tuple(float(x) for x in v)  # noqa: E731
    # つなぎの Z に谷を付ける(2026-12-13 ユーザー指示: F 管 4 と交わる所で表面の距離 0.2 になるよう早めに Z を下げる)。
    # Bézier を長さで分けた割合 u に対して F3_DIP·bump(u)、bump は u = F3_DIP_U(F 管 4 と交わる所)で 1、両端で 0 の 7 次 smootherstep の山
    # (両端で 3 階微分まで 0 なので、直線・沿う曲線と G2 のまま)。谷 6.5 で隙間 0.26(6.25 では 0.2 に届かない)
    bze = Bezier(*[tp(v) for v in bz])
    uu = np.linspace(0.0, 1.0, 161)
    bp = np.array([tuple(bze.position_at(x)) for x in uu])

    def g(x):
        x = np.clip(x, 0.0, 1.0)
        return x**4 * (35 - 84 * x + 70 * x**2 - 20 * x**3)

    bp[:, 2] -= F3_DIP * np.where(uu < F3_DIP_U, g(uu / F3_DIP_U), g((1 - uu) / (1 - F3_DIP_U)))
    join = Spline(*[tp(v) for v in bp], tangents=[tp(d0), tp(tt)])
    # 沿う曲線: 合流点から、下側を −X へ進んで x が F3_LEAVE_X になるまで(2026-12-13 ユーザー指示: (−32.169, −137.528) のあたりから離れる)
    hit = np.where((np.arange(len(Q)) > k) & (Q[:, 1] < -100.0) & (np.gradient(Q[:, 0]) < 0) & (Q[:, 0] <= F3_LEAVE_X))[0]
    k_end = int(hit[0])
    idx = list(range(k, k_end, 10)) + [k_end]
    t2 = (Q[k_end + 1] - Q[k_end - 1]) / (2 * h)
    acc2 = (Q[k_end + 1] - 2 * Q[k_end] + Q[k_end - 1]) / h**2
    te = t2 / np.linalg.norm(t2)
    kv2 = (acc2 - np.dot(acc2, te) * te) / np.linalg.norm(t2) ** 2
    along = Spline(*[tp(Q[i]) for i in idx], tangents=[tp(tt), tp(te)])
    # 1番管から離れて、右へ開いた円弧状(C 字)に回り、x 0・y −44.35 で +X を向く(−43.9 では 1番管と表面の距離 1.55 だったので 2 に)(ベル平面の中)。G2 の 5 次 Bézier
    # (始点は沿う曲線の曲率、終点は曲率 0 で直線へ)。H は 2.5 刻みで探して 32.5・35、最小曲げ半径 44.6、x の最小 −67.5
    import valve_layout as L

    M = L.bell_matrix()
    nb, ob = M[:3, 2], M[:3, 3]

    def onplane(v):  # 平面図の点をベル平面へ(Z 方向に)
        v = np.array(v, dtype=float)
        v[2] = ob[2] - (nb[0] * (v[0] - ob[0]) + nb[1] * (v[1] - ob[1])) / nb[2]
        return v

    q0 = Q[k_end]
    pe = onplane([F3_C_END[0], F3_C_END[1], 0.0])
    dx = onplane(pe + [1.0, 0.0, 0.0]) - pe
    dx = dx / np.linalg.norm(dx)
    c0, c1 = F3_C_H
    cbend = Bezier(*[tp(v) for v in (q0, q0 + c0 * te, q0 + 2 * c0 * te + 1.25 * c0 * c0 * kv2, pe - 2 * c1 * dx, pe - c1 * dx, pe)])
    # その先(2026-12-13 ユーザー指示): O の先の直線を、第 1 の F 右の枝管(knuckle_L2_135)の出口から出した直線 F3_V1_STRAIGHT の
    # 端面と同じ x まで伸ばし、2 つの端面(+X 向きと −X 向き)を C 字の 5 次 Bézier で単純に結ぶ(制御点は両端の直線の上、端の曲率 0 で G2)。
    # 2 本の直線を通る平面(2 つの端面と X 軸を含む)の中の C 字。H は 0.5 刻みで最小曲げ半径が最大(F3_C2_H、ほかの管との重なりは見ない)。
    # (その前の案: x 92.5 から上から見て「⊃」の u_bow で Z を下げる、最小曲げ半径 14.8。取りやめ)
    import valve_row as VR

    e1, d1 = L.knuckle_end(VR.VALVES["valve1"], "knuckle_L2_135")
    e1, d1 = np.array(e1), np.array(d1)
    q1 = e1 + F3_V1_STRAIGHT * d1  # 第 1 から出した直線の端面
    ua = np.array([q1[0], pe[1], pe[2]])
    xd = np.array([1.0, 0.0, 0.0])
    ha, hc = F3_C2_H  # 左右対称: 端から 1 つ目の制御点まで ha、2 つ目まで hc(どちらも端の直線の上なので端の曲率 0、G2)
    cc = Bezier(*[tp(v) for v in (ua, ua + ha * xd, ua + hc * xd, q1 + hc * xd, q1 + ha * xd, q1)])
    # 2026-12-13 ユーザー指示: 製作しやすいよう O の先の直線を x = F3_SPLIT_X で切って 2 つの部品に(第 1 に近い方が F 管 3A)
    pc = np.array([F3_SPLIT_X, pe[1], pe[2]])
    tail = [Line(tp(pe), tp(pc)), Line(tp(pc), tp(ua)), cc, Line(tp(q1), tp(e1))]
    edges = [Line(tp(p0), tp(s0)), join, along, cbend] + tail
    # MakePipe はこの長いスプラインで遅く、形も不正になったので、曲線の辺は芯線に垂直な円のロフトで作る(2番管と同じ)
    from build123d import Compound, Wire

    pieces = [_tube([e])[0] if e.geom_type.name == "LINE" else _sweep_tube(e) for e in edges]
    return Compound(pieces), Wire(edges)


def f_tube_3_parts() -> dict:
    """F 管 3 を x = F3_SPLIT_X(O の先の直線の上)で切った 2 つの部品(2026-12-13 ユーザー指示)。
    F 管 3A: 切れ目から U 字を通って第 1 の F 右の枝管まで。F 管 3B: F の中管 1 から切れ目まで。"""
    from build123d import Compound

    sol, w = f_tube_3()
    pieces = list(sol)
    k = next(i for i, e in enumerate(w.edges()) if e.geom_type.name == "LINE" and abs(e.position_at(1.0).X - F3_SPLIT_X) < 1e-6)
    return {"f_tube_3a": Compound(pieces[k + 1 :]), "f_tube_3b": Compound(pieces[: k + 1])}


def f_tube_3_v1():
    """F 管 3 の第 1 側(2026-12-13 ユーザー指示: つながる先の第 1 の F 右の枝管(knuckle_L2_135、B♭ 右 knuckle_L1_135 の 1 段下)の
    出口から逆にたどる。まず軸の向きに直線 F3_V1_STRAIGHT = 30)。"""
    import numpy as np
    from build123d import Line

    import valve_layout as L
    import valve_row as VR

    e, d = L.knuckle_end(VR.VALVES["valve1"], "knuckle_L2_135")
    e, d = np.array(e), np.array(d)
    tp = lambda v: tuple(float(x) for x in v)  # noqa: E731
    return _tube([Line(tp(e), tp(e + F3_V1_STRAIGHT * d))])


def pipe(path, d: float):
    """円断面(直径 d)を path に沿って掃引した中実。build123d の sweep(MakePipeShell)はこの曲線で失敗したので、
    model202611 の吹込管の支柱(mouthpipe_stay.py)と同じく BRepOffsetAPI_MakePipe(DiscreteTrihedron)を使う。"""
    from build123d import Circle, Plane, Solid
    from OCP.BRepOffsetAPI import BRepOffsetAPI_MakePipe
    from OCP.GeomFill import GeomFill_Trihedron

    sec = (Plane(origin=path.start_point(), z_dir=path.tangent_at(0.0)) * Circle(d / 2)).face()
    mp = BRepOffsetAPI_MakePipe(path.wrapped, sec.wrapped, GeomFill_Trihedron.GeomFill_IsDiscreteTrihedron, False)
    mp.Build()
    return Solid.cast(mp.Shape()) if isinstance(Solid.cast(mp.Shape()), Solid) else Solid(mp.Shape())


def min_bend_radius(path, n: int = 4000) -> float:
    """曲がる部分(2 本目の辺)の、芯線の最小曲げ半径。弧長で細かく分けた点の、隣り合う弦の向きの変化から(パラメータの間隔によらない)。"""
    import numpy as np

    e = path.edges()[1]
    X = np.array([tuple(e.position_at(k / n)) for k in range(n + 1)])
    d = np.diff(X, axis=0)
    ln = np.linalg.norm(d, axis=1)
    tv = d / ln[:, None]
    ang = np.linalg.norm(np.diff(tv, axis=0), axis=1)
    return float((ln[:-1] / np.maximum(ang, 1e-12)).min())
