"""b3bow の中心線のスプライン化(曲率が穏やかに変動する G2 のスプライン)。方法は bow_spline.py。
表面最近接距離(自分自身との)は 3.4 以上にする(胃袋形は曲がりが入れ子になるため)。
いちばん近づく位置は、内側の円弧の底(-Y、芯線の接線が X 方向)にする(bow_spline.BOTTOM_CLOSEST、2026-12-17 採用)。
  uv run python cad/bows/ocp/b3bow_spline.py
"""

from bow_spline import report

if __name__ == "__main__":
    report("b3bow", gap=3.4)
