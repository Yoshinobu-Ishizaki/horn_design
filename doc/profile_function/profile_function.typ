// メンズール(bore profile)の関数族と曲率平均 Λ
// コンパイル(リポジトリのルートで): typst compile --root . doc/profile_function/profile_function.typ
// 数値と図は impedance/profile_function/(sweep.py → analysis.py)で作り直す。

#set document(title: "メンズールの関数族と曲率平均 Λ")
#set page(paper: "a4", margin: (x: 20mm, y: 22mm), numbering: "1")
#set text(font: ("New Computer Modern", "IPAexMincho"), size: 10pt, lang: "ja")
#set par(justify: true, leading: 0.8em, first-line-indent: 0em)
#set heading(numbering: "1.1")
#show heading: set text(font: "IPAexGothic", weight: "bold")
#show heading.where(level: 1): it => { v(0.6em); it; v(0.3em) }
#set math.equation(numbering: "(1)")
#show figure.caption: set text(size: 9pt)
#set table(stroke: 0.4pt + luma(160), inset: (x: 4pt, y: 3pt))
#show table: set text(size: 8pt)
#show raw: set text(size: 8.5pt)

#let tj = json("../../impedance/profile_function/tables.json")
#let L = $Lambda$
#let hd(..xs) = xs.pos().map(x => table.cell(fill: luma(235))[*#x*])
#let num(x, d) = str(calc.round(x, digits: d))

#align(center)[
  #text(size: 17pt, font: "IPAexGothic", weight: "bold")[メンズールの関数族と曲率平均 $Lambda$] \
  #v(0.2em)
  #text(size: 10.5pt)[log 型・指数型・$p$ べき乗型を 1 つの族として見る(吹込管とベル)] \
  #v(0.3em)
  #text(size: 9pt)[horn_design / doc/profile_function — 2026-12-09]
]

#v(0.5em)

#block(fill: luma(245), inset: 8pt, radius: 3pt, width: 100%)[
  *要点*

  + メンズール(bore profile)を $D(x) = D_0 + (D_1 - D_0) phi(x\/L)$ と正規化し、形を $phi(u)$($phi(0)=0$、$phi(1)=1$)だけで表す。
    局所の曲がりを $lambda(u) = -phi''\/phi'$、その平均を *曲率平均* $Lambda = integral_0^1 lambda dif u = ln(phi'(0)\/phi'(1))$ とする。
    $Lambda$ は両端の傾きの比の対数で、径と長さの尺度によらない。$phi$ は $lambda(u)$ から一意に決まる(@sec-lambda)。
  + log 型・指数型・冪型(Bessel ホーン)・双曲線・2 次式は、どれも「$-phi''\/phi'^m$ が一定」の 1 つの族 $phi_p$ に入る($m = (p+2)\/(p+1)$)。
    $Lambda$ を与えると $k = e^(Lambda\/(p+1)) - 1$ と閉じた形で決まり、*形は $(Lambda, p)$ の 2 つで表せる*:
    $Lambda$ は曲がりの総量、$p$ はその配り方(@sec-family)。log 型の $s$ は $Lambda$ そのもの。
  + グラフを反対角線で折り返す双対は $Lambda$ と膨らみ $h$ を保ち、$p$ を $1\/p$ に移す。log 型 ↔ 指数型、$p = -1\/2$ ↔ 2 次式、双曲線は自分自身(@sec-sym)。
  + 小さな $Lambda$ では $phi approx u + Lambda/2 u(1-u)$ がどの $p$ でも成り立ち、$h approx Lambda\/8$。
    $p$ による違いは $Lambda^2$ の次数で、指数型との差は最大 $sqrt(3) Lambda^2 \/ (216 abs(p+1))$。吹込管($Lambda tilde 1.75$)で $p$ が効きにくく、ベル($Lambda approx 7.6$)で効く理由はこれ(@sec-small)。
  + model202611 で計算した入力インピーダンス:吹込管では $Lambda$ が主なつまみ(1 あたり Bb f' 約 +6 セント、低い倍音 約 −0.9 dB、高い倍音 約 +0.7 dB)。
    同じ $Lambda$ でも $p$ で膨らみの位置が動き、高い倍音で最大 0.6 dB 違う。ベルでは同じ $Lambda$ で $p$ を変えるとリムの角度が 37〜83° 動き、f' は基準から −65〜+60 セント動く(@sec-imp)。
]

= 正規化と記号 <sec-norm>

$x$ は芯線に沿った長さ [mm]、$D$ は内径 [mm]。区間 $[0, L]$ の両端の径を $D_0 = D(0)$、$D_1 = D(L)$ として

$ D(x) = D_0 + (D_1 - D_0) thin phi(u), quad u = x/L, quad phi(0) = 0, quad phi(1) = 1 $ <eq-norm>

と書く。$phi$ は単調に増える。$phi'' < 0$(上に凸)のとき、$D_1 > D_0$ の吹込管では入口側で速く広がる中膨らみの形、
$D_1 < D_0$ のベル($x$ はリムから)ではリムの近くで急に細くなる形になる。直線のテーパーは $phi = u$。

#figure(
  table(
    columns: 3,
    align: (left, left, left),
    ..hd[部品][$x$ と区間][このリポジトリでの形],
    [吹込管], [マウスピースの出口から、$L = 450$、$D_0 = 7.5$、$D_1 = 12$], [log 型 $s = 1.75$(`mouthpipe_try.bore`、2026-11-28 採用)],
    [ベル(bell03)], [リムから、$L = 1450$、$D_0 = 300$、$D_1 = 12$], [$D = D_0 + (D_1 - D_0 - q L) phi_p (u) + q L u + delta D$、$p = 1.587$、$k = 18.16$(`mensur/bell/bell03_phi.md`)],
  ),
  caption: [正規化の対象。ベルは 1 次の項 $q L u$ と局所の摂動 $delta D$ を $phi$ の外に持つ。],
)

ベルの $Lambda$ は $phi_p$ の部分で定義する($Lambda_phi$ = #num(tj.bell_base.Lam, 4))。
$q$ と $delta D$ を含めた径そのものの値 $ln(D'(0)\/D'(L))$ は #num(tj.bell_lamD_base, 2) で、少し小さい。

= 曲率の密度 $lambda$ と曲率平均 $Lambda$ <sec-lambda>

== 定義

$ lambda(u) = - (phi''(u))/(phi'(u)) = - dif/(dif u) ln phi'(u), quad
  Lambda = integral_0^1 lambda(u) dif u = ln (phi'(0))/(phi'(1)) = ln (D'(0))/(D'(L)) $ <eq-lambda>

$lambda$ は「傾きが単位長さあたり何割減るか」で、$Lambda$ はその総量。
$D$ を定数倍しても、$x$ を伸縮しても(正規化をやり直しても)$Lambda$ は変わらない。
$lambda >= 0$ がいたるところで成り立つことと、$phi$ が上に凸であることは同じ。$Lambda > 0$ だけでは上に凸とは限らない。

== $lambda$ から $phi$ を作る

@eq-lambda を積分すると $phi' = C exp(-integral_0^u lambda)$ で、$phi(1) = 1$ から $C$ が決まる:

$ phi(u) = (integral_0^u e^(-Lambda_c (t)) dif t)/(integral_0^1 e^(-Lambda_c (t)) dif t), quad Lambda_c (u) = integral_0^u lambda(t) dif t $ <eq-recon>

つまり *単調な $phi$ と、関数 $lambda(u)$ は一対一に対応する*。関数形を選ぶことは「曲がり $lambda$ を区間にどう配るか」を選ぶことで、
$Lambda$ はその総量、配り方は $lambda\/Lambda$ の形が決める。
$Lambda$ が同じでも、曲がりを入口に集める形、ならす形、出口に集める形がある(@fig-phi)。

== もう 1 つの局所量 $mu$

$ mu(u) = - (phi'')/(phi'^2) = dif/(dif u) 1/(phi'), quad M = integral_0^1 mu dif u = 1/(phi'(1)) - 1/(phi'(0)) $

`mensur/mouthpipe/hinge_family.py` の $w = 1\/D'$ の傾き $w'$ はこの $mu$ にあたる($w' = mu \/ (D_1 - D_0)$)。
log 型は $mu$ が一定の形で、hinge 族は「$mu$ を $L_2$ の前後で別の一定値にしたもの」。
$lambda$ と $mu$ は @sec-sym の双対で入れ替わる。

== 他の量との関係

- *裏返し* $1 - phi(1 - u)$(直線の中点について点対称)は $lambda(u) -> -lambda(1-u)$、$Lambda -> -Lambda$。上に凸と下に凸を入れ替える。
- *曲率の比* $rho = phi''(0)\/phi''(1) = (lambda(0) phi'(0))\/(lambda(1) phi'(1)) = e^Lambda dot lambda(0)\/lambda(1)$。
- *KL ダイバージェンス*(`phi_family.py`)$"KL" = integral_0^1 phi' ln phi' dif u$ は、小さな $Lambda$ で $phi' approx 1 + Lambda(1\/2 - u)$ から $"KL" approx Lambda^2 \/ 24$。
  log 型では厳密に $"KL" = ln (sinh(Lambda\/2))/(Lambda\/2)$($Lambda = 1.75$ で 0.1245、$Lambda^2\/24$ = 0.1276)。KL は膨らみの量の 2 乗にあたる量で、$Lambda$ の代わりにはならない。

= $phi_p$ 族:$-phi''\/phi'^m$ が一定の形 <sec-family>

== 微分方程式から

$mu$ が一定(log 型)、$lambda$ が一定(指数型)を一般にして、ある $m$ について

$ -phi'' = c thin phi'^m quad (c "は定数") $ <eq-ode>

となる形を考える。$g = phi'$ とおくと $g' = -c g^m$ で、$m != 1$ なら $g^(1-m)$ が $u$ の 1 次式になり、$g prop (1 + k u)^(-1\/(m-1))$。
$p + 1 = 1\/(m-1)$ とおいて正規化すると

$ phi_p (u; k) = (1 - (1 + k u)^(-p))/(1 - (1 + k)^(-p)), quad m = (p+2)/(p+1) $ <eq-phip>

を得る(`phi_family.py`・`three_point_forms.py` の $phi_p$ と同じ式)。その $lambda$ と $Lambda$ は

$ lambda(u) = ((p+1) k)/(1 + k u), quad Lambda = (p+1) ln(1+k), quad k = e^(Lambda\/(p+1)) - 1 $ <eq-lamk>

で、*$Lambda$ を与えれば $k$ は閉じた形で決まる*。そこで形を $(Lambda, p)$ で表す。
$p$ はすべての実数(−1 を除く)を取れて、$p < -1$ では $-1 < k < 0$ になり、$lambda$ は出口に向かって増える。
$m = 1$($p = plus.minus infinity$)は指数型。曲率の比は

$ rho = (phi''(0))/(phi''(1)) = (1 + k)^(p+2) = e^(m Lambda) $ <eq-rho>

で、$Lambda$ をそろえると $rho$ は $m$ だけで決まる。

#figure(
  table(
    columns: 6,
    align: (center, center, left, left, left, left),
    ..hd[$p$][$m$][名前][$phi(u)$][$lambda(u)$][これまでの使い方],
    [$-1 < p < 0$], [$> 2$], [冪型(上に凸)], [$((1+k u)^(-p) - 1)/((1+k)^(-p) - 1)$], [入口に集中], [`make_mouthpipe.py` の $a(x+b)^(p') + d$、$p' = -p$],
    [$0$], [$2$], [log 型], [$ln(1 + k u)\/ln(1+k)$], [$k\/(1 + k u)$、$k = e^Lambda - 1$], [吹込管(採用)。$s = Lambda$],
    [$1$], [$3\/2$], [双曲線], [$(1+k) u\/(1 + k u)$], [$2k\/(1+k u)$], [双対で自分自身],
    [$p > 0$], [$(1, 2)$], [Bessel ホーン], [@eq-phip], [], [ベル $a\/(x+b)^p + c$(bell03 は $p$ = 1.587)],
    [$plus.minus infinity$], [$1$], [指数型], [$(1 - e^(-Lambda u))\/(1 - e^(-Lambda))$], [$Lambda$(一定)], [],
    [$-2$], [$0$], [2 次式], [$1 - (1 - u)^2$ 型の放物線], [出口に集中], [$phi''$ が一定、$rho = 1$],
    [$p -> -1$], [$plus.minus infinity$], [直線], [$u$], [端に集中(デルタ関数)], [$Lambda$ を保つと端に角ができる],
  ),
  caption: [$phi_p$ 族の主なもの。2 次式は $k<0$ の $phi_(-2) = ((1+k u)^2 - 1)\/((1+k)^2 - 1)$。],
) <tab-family>

これまでに使った形は、すべてこの族の点になる。

- 吹込管の log 型 $D = d_0 + (d_1 - d_0) ln(1 + (e^s - 1) u)\/s$ は $(Lambda, p) = (s, 0)$。`impedance/mouthpipe` の $s$ の振りは、そのまま $Lambda$ の振り。
- `make_mouthpipe.py` の $D = d_0 (d_1\/d_0)^(phi(u))$ は、$ln D$ を log 型の $phi$ で正規化したもの($ln D$ について $p = 0$)。
- ベルの冪型 $D = a\/(x + b)^p + c$ は $p > 0$、$k = L\/b$。bell03 は $(Lambda, p)$ = (#num(tj.bell_base.Lam, 3), 1.587)。
- `phi_family.py` の「$p$ と $k$ は $(p+1) k$ の組でしか効かない」の $(p+1) k$ は、小さな $k$ での $Lambda$ そのもの。

#figure(
  image("fig/phi_lambda.png", width: 100%),
  caption: [$Lambda$ をそろえた $phi_p$。左: 吹込管の $Lambda$ = 1.75、右: ベルの $Lambda$ = 7.64。上は形(左は直線からのずれ $phi - u$)、下は $lambda(u)$。
    $p > -1$ は曲がりが入口($u = 0$)に寄り、$p$ が大きいほどならされ、指数型で一定、$p < -1$(2 次式、$p = -4$)では出口に寄る。],
) <fig-phi>

= 対称性:裏返しと双対 <sec-sym>

== 裏返し

$1 - phi_p (1 - u; k) = phi_p (u; -k\/(1+k))$(`phi_family.py`)。$p$ はそのままで $Lambda -> -Lambda$。

== 双対(反対角線についての折り返し)

グラフを反対角線 $u + phi = 1$ について折り返す変換

$ cal(R)[phi](u) = 1 - phi^(-1)(1 - u) $ <eq-dual>

は上に凸を上に凸に移す。逆関数の微分から $cal(R)[phi]$ の $lambda$ は元の $mu$ を並べ替えたもの

$ lambda_cal(R) (u) = mu(t), quad t = phi^(-1)(1-u) $

になり、$Lambda_cal(R) = integral mu(t) phi'(t) dif t = integral lambda(t) dif t = Lambda$。*双対は $Lambda$ を保ち、$lambda$ と $mu$ を入れ替える*。
@eq-ode の指数は $m -> 3 - m$ に移り、$phi_p$ 族の中では

$ cal(R)[phi_p] = phi_(1\/p) quad (Lambda "は同じ") $ <eq-dualp>

となる。直線からの最大のずれ(反対角線方向の距離)も保たれるので、*双対の組は $Lambda$ と膨らみ $h$ が同じで、膨らみの位置 $u_h$ だけが違う*。

#figure(
  table(
    columns: 4,
    ..hd[$p$][$1\/p$][組][性質],
    [$0$(log)], [$infinity$(指数)], [log ↔ 指数], [$mu$ が一定 ↔ $lambda$ が一定],
    [$-1\/2$], [$-2$(2 次式)], [入口に集中 ↔ 出口に集中], [$m = 3$ ↔ $m = 0$],
    [$1$(双曲線)], [$1$], [自分自身], [$m = 3\/2$],
    [$1.587$(bell03)], [$0.630$], [], [],
  ),
  caption: [双対の組。数値で確かめた(付録 A、差は $10^(-10)$ 程度)。],
)

#figure(
  image("fig/dual.png", width: 100%),
  caption: [双対の組($Lambda$ = 3)。実線と破線が組。左の点線が反対角線。中と右で $lambda$ と $mu$ が入れ替わる。],
) <fig-dual>

裏返しと双対を合わせると逆関数($u$ と $phi$ の入れ替え)になり、$(Lambda, p) -> (-Lambda, 1\/p)$。

= 小さな $Lambda$ での展開 <sec-small>

@eq-lamk を $Lambda$ で展開すると

$ lambda(u) = Lambda + Lambda^2/(p+1) (1/2 - u) + O(Lambda^3) $

で、*1 次ではどの $p$ でも $lambda = Lambda$(一定)*。$p$ は 2 次の「傾き」$1\/(p+1)$ として初めて出る。これを @eq-recon に入れると

$ phi_p (u) = u + Lambda/2 u(1-u) + (dots.c)_(p "によらない") + Lambda^2/(12(p+1)) u(1-u)(1-2u) + O(Lambda^3) $ <eq-expand>

1. *膨らみ* $h = max(phi - u)$ は $u = 1\/2$ の近くで $h = Lambda\/8 + O(Lambda^3)$。裏返しで $h(-Lambda) = -h(Lambda)$ なので、偶数次の項はない。
   吹込管なら $h_"mm" approx (D_1 - D_0) Lambda \/ 8$。`impedance/mouthpipe` の $s = 0.5$ で 0.259 mm と予測でき、表の 0.258 と合う。
2. *$p$ による形の差* は $u(1-u)(1-2u)$ の形(膨らみの位置を入口・出口へずらす)で、指数型との差の最大は
   $ max abs(phi_p - phi_infinity) approx sqrt(3) / 216 thin Lambda^2 / abs(p+1) $ <eq-c2>
   $Lambda$ = 0.01 で数値との比は #num(tj.ratio.at("log"), 4) のように 1 に近い(付録 A)。
3. *吹込管とベルの違い*:吹込管の $Lambda tilde 1.75$ では log 型と指数型の差は $phi$ で約 0.025、径で約 0.1 mm。
   ベルの $Lambda approx 7.6$ では差は $Lambda^2$ に比例して 20 倍になり、$phi$ で 0.3 を超える(@fig-scaling)。
   これが「3 点を決めると吹込管では $p$ が効かないが、ベルでは効く」(`phi_family.py`・`three_point_forms.py`)の理由。

#figure(
  image("fig/scaling.png", width: 100%),
  caption: [左: 指数型との差の最大(実線)と 2 次の近似 @eq-c2(破線)。$Lambda lt.tilde 1$ でよく合い、$Lambda^2$ に比例する。
    右: 膨らみ $h$。$Lambda lt.tilde 1$ ではどの $p$ でも $Lambda\/8$ に乗り、大きな $Lambda$ で $p$ ごとに分かれる。$p = -1\/2$ と 2 次式、log と指数は双対で同じ $h$。],
) <fig-scaling>

= 形の特徴量の表 <sec-table>

#figure(
  table(
    columns: 12,
    align: (center, left) + (right,) * 10,
    ..hd[$Lambda$][名前][$p$][$m$][$k$][$phi'(0)$][$phi'(1)$][$rho$][$M$][$h$][$u_h$][KL],
    ..tj.shape.flatten(),
  ),
  caption: [$Lambda$ をそろえた $phi_p$ の特徴量。$M = integral mu$、$h, u_h$ は $phi - u$ の最大とその位置、KL $= integral phi' ln phi'$。
    log 型の $M$ は $Lambda$ に等しい。双対の組(log と exp、$p = -0.5$ と 2 次式)は $h$ が同じで $u_h$ が違う。],
) <tab-shape>

= 入力インピーダンス <sec-imp>

== 計算の条件

model202611 のメンズールで計算する(`impedance/model202611/model_imp.py` と同じ組み方)。

- マウスピースはカップ関数の base、長さは CAD の芯線(`bb_lengths.csv`、Bb 全長 2756.006)、F 管は F 迂回路を足す。
- 右手補正(220 mm)はベル側だけに掛ける。calcimp 0〜1500 Hz、24 ℃、a' = 442 Hz。
- 吹込管は $D = 7.5 + 4.5 thin phi(u)$、$u = $(入口からの長さ − 差込 18)/450、その先 ⌀12。シャンクは変えない。
- ベルは $q$ と $delta D$ を残して $phi_p$ だけを替える。リムの径 300 と ⌀12 の位置 1450 は変えない。
- 全長と F 迂回路は変えない(音程の合わせ直しはしない)。

基準(log 型 $Lambda$ = 1.75 + bell03)は Bb 管の f'(第6倍音)が #num(tj.base.Bb.ref_cents, 1) セント・#num(tj.base.Bb.ref_dB, 2) dB、
F 管の f'(第8倍音)が #num(tj.base.F.ref_cents, 1) セント・#num(tj.base.F.ref_dB, 2) dB。
元の式との差は吹込管 #tj.check_str.mouthpipe mm、ベル #tj.check_str.bell mm で、`model_imp.py` の行で計算した値と同じ
(`model_imp.txt` の +11.4 セントは、それより前の計算)。

以下の表は基準との差で、「低」は Bb 管の第2〜4・F 管の第3〜5、「高」は Bb 管の第8〜10・F 管の第10〜12 の dB の平均の差、f' は f' のセントの差。

== 吹込管

#figure(
  table(
    columns: 12,
    align: (center, left) + (right,) * 10,
    table.header(
      table.cell(rowspan: 2, fill: luma(235))[*組*], table.cell(rowspan: 2, fill: luma(235))[*形*],
      table.cell(rowspan: 2, fill: luma(235))[*$p$*], table.cell(rowspan: 2, fill: luma(235))[*$Lambda$*],
      table.cell(rowspan: 2, fill: luma(235))[*$h$ [mm]*], table.cell(rowspan: 2, fill: luma(235))[*$x_h$*],
      table.cell(colspan: 3, fill: luma(235))[*Bb 管*], table.cell(colspan: 3, fill: luma(235))[*F 管*],
      ..hd[f' [セント]][低 [dB]][高 [dB]][f' [セント]][低 [dB]][高 [dB]],
    ),
    ..tj.mp.flatten(),
  ),
  caption: [吹込管の $phi$ を替えたときの差(基準: log 型 $Lambda$ = 1.75)。組 a: log 型で $Lambda$ を振る、b: $Lambda$ をそろえて $p$ を変える、c: 膨らみ $h$ を基準(0.945 mm)にそろえて $p$ を変える。],
) <tab-mp>

#figure(image("fig/mp_shape.png", width: 100%), caption: [吹込管の直線のテーパーからの差。点は $(x_h, h)$。]) <fig-mpshape>
#figure(image("fig/mp_db.png", width: 100%), caption: [ピークの高さの差(基準との差、dB)。上 Bb 管、下 F 管。]) <fig-mpdb>
#figure(image("fig/mp_cents.png", width: 100%), caption: [倍音の並びの差(各倍音のセントから f' のセントを引いた値の、基準との差)。全長を合わせ直したときの倍音の並びの違いにあたる。]) <fig-mpcents>

*分かったこと*

1. *$Lambda$ が主なつまみ*(組 a)。$Lambda$ = 0 → 3 で Bb f' は −10.8 → +7.3 セント(1 あたり約 +6 セント)、
   低い倍音は +1.74 → −1.04 dB(1 あたり約 −0.9 dB)、高い倍音は −1.14 → +0.96 dB(約 +0.7 dB)。
   分かれ目は約 350 Hz(Bb の第6・F の第8)で、`impedance/mouthpipe` の結果(上流が RefHorn)と同じ傾向。
2. *$Lambda$ をそろえても、$p$ で 0.6 dB 程度違う*(組 b)。$Lambda$ = 1.75 で、双曲線は log 型とほぼ同じ(0.1 dB 以内)、
   指数型は高い倍音が −0.28 dB、2 次式は低い倍音 +0.37・高い倍音 −0.64 dB、f' −4.3 セント。$Lambda$ = 3 では差がさらに開く。
3. *$h$ をそろえても違いは残り、膨らみの位置 $x_h$ の順に並ぶ*(組 c)。Bb 管の高い倍音は
   $x_h$ = 130($p = -0.5$)+0.21、162(log)0、178(双曲線)−0.14、193(指数)−0.28、225(2 次式)−0.54 dB で、約 −0.008 dB/mm。
   f' も同じ順に +0.5 → −2.9 セント。膨らみが出口側にあるほど高い倍音が下がる。
4. 双対の組(log と指数、$p = -0.5$ と 2 次式)は $Lambda$ と $h$ が同じで $x_h$ だけが違う。その差が、そのまま音響の差になる。
   したがって吹込管の形は、$(Lambda, p)$ か、それと同じ情報の $(h, x_h)$ の 2 つで評価するのがよい。1 つの量(KL、$h$、$Lambda$)だけでは決まらない。

== ベル

#figure(
  table(
    columns: 13,
    align: (center, left) + (right,) * 11,
    table.header(
      table.cell(rowspan: 2, fill: luma(235))[*組*], table.cell(rowspan: 2, fill: luma(235))[*形*],
      table.cell(rowspan: 2, fill: luma(235))[*$p$*], table.cell(rowspan: 2, fill: luma(235))[*$Lambda$*],
      table.cell(rowspan: 2, fill: luma(235))[*$k$*], table.cell(rowspan: 2, fill: luma(235))[*リム [°]*],
      table.cell(rowspan: 2, fill: luma(235))[*$Lambda_D$*],
      table.cell(colspan: 3, fill: luma(235))[*Bb 管*], table.cell(colspan: 3, fill: luma(235))[*F 管*],
      ..hd[f' [セント]][低 [dB]][高 [dB]][f' [セント]][低 [dB]][高 [dB]],
    ),
    ..tj.bell.flatten(),
  ),
  caption: [ベルの $phi_p$ を替えたときの差(基準: bell03、$p$ = 1.587、$Lambda$ = 7.639)。組 d: $Lambda$ をそろえて $p$ を変える、e: $p$ = 1.587 で $Lambda$ を ±10 %。
    $Lambda_D = ln(D'(0)\/D'(L))$ は $q$・$delta D$ を含めた径そのものの値。リムはリムの開き角。],
) <tab-bell>

#figure(image("fig/bell_shape.png", width: 100%), caption: [ベルの径。左はリムから 400 mm、右は全体(対数軸)。]) <fig-bellshape>
#figure(image("fig/bell_db.png", width: 100%), caption: [ベルを替えたときのピークの高さの差(左)と倍音の並びの差(右)。]) <fig-belldb>

*分かったこと*

1. *ベルでは $Lambda$ をそろえても形は大きく違う*。$Lambda$ = 7.64 で $p$ = 0.5 → $infinity$ と変えると、リムの開き角は 83.4° → 36.9°、
   Bb f' は −64.8 → +59.5 セント($p$ = 4)の範囲で動く。指数型(リム 36.9°)は Bb 管の高い倍音が 5 dB 下がる。
   @sec-small のとおり、$Lambda approx 7.6$ では $p$ が形の主な部分を決める。
2. *$Lambda$ もよく効く*。$p$ を保って $Lambda$ を ±10 % 動かすとリムは 64.5° / 75.5° になり、+10 % では Bb f' が −138 セント、低い倍音が −2.4 dB と大きく動く
   (リムから 100〜900 mm の径が細くなり(@fig-bellshape)、倍音の並びそのものが変わる。第2倍音が 117.7 → 83.9 Hz)。
3. ベルの設計の条件(リムの角度、途中の径、⌀12 になる位置)は $(Lambda, p)$ と一対一に対応する。
   ベルについては「$Lambda$ が同じなら似た音」とは言えず、$(Lambda, p)$ の組、あるいはリムの角度と喉の形で考える必要がある。

= まとめ <sec-summary>

#table(
  columns: 3,
  align: (left, left, left),
  ..hd[][吹込管($Lambda tilde 1$〜$3$)][ベル($Lambda tilde 7$〜$8$)],
  [形を決めるもの], [$Lambda$ が 1 次。$p$ は $Lambda^2$ の次数で膨らみの位置を動かす], [$Lambda$ と $p$ の両方。$p$ で形の主な部分が変わる],
  [$p$ による形の差], [0.1〜0.3 mm 程度], [リムの角度で数十度],
  [音響への効き], [$Lambda$:1 あたり f' 約 +6 セント、低い倍音 −0.9 dB、高い倍音 +0.7 dB。$p$($x_h$):高い倍音で ±0.6 dB 程度], [$p$ でも $Lambda$ でも f' が数十〜百セント動く],
  [扱いやすい表し方], [$(Lambda, p)$、または $(h, x_h)$], [$(Lambda, p)$ ↔ リムの角度と喉の形],
)

- 関数形の選択は「曲がり $lambda(u)$ の配り方」の選択で、$phi_p$ 族は配り方を単調な 1 パラメータ $p$ で動かす族。
  log 型($mu$ 一定)と指数型($lambda$ 一定)は双対で、双曲線はその真ん中(自分自身に双対)。
- `phi_family.py` の 5(膨らみを太い側に寄せる形は作れない)は、$p > -1$ に限った話。$p < -1$ を許せば出口に曲がりを集めた上に凸の形(2 次式など)が同じ式で作れる。
- これまでの結論(吹込管は log 型 1 つで足りる、ベルは 4 条件の冪型が要る)は、@eq-expand の $Lambda^2\/(p+1)$ の大きさで説明できる。

== 残っていること

- 吹込管の $(Lambda, p)$ の選び方:$Lambda$ で低い倍音と高い倍音の配分を決め、$p$(膨らみの位置)で高い倍音を微調整する、という使い方を、全長を合わせ直したうえで確かめる。
- ベルの $(Lambda, p)$ と設計の条件(リムの角度・途中の径)の対応表。双対 $p <-> 1\/p$ がベルの設計で意味を持つか。
- 音響の側からの量(Webster の $D''\/D$ など)と $lambda$ の関係。

#pagebreak()

#heading(numbering: none)[付録 A 数値での確認]

`uv run python impedance/profile_function/families.py` の出力(差の最大、または比 − 1)。

#table(
  columns: 2,
  align: (left, right),
  ..hd[式][値],
  ..tj.checks.flatten(),
)

2 次の近似 @eq-c2 と数値の比($Lambda$ = 0.01):
#tj.ratio.pairs().map(((k, v)) => [#k: #str(calc.round(v, digits: 4))]).join([、])。

#heading(numbering: none)[付録 B 作り直し方]

```
uv run python impedance/profile_function/families.py   # 式の確認
uv run python impedance/profile_function/sweep.py      # インピーダンス(約 30 秒)→ result_sweep.json
uv run python impedance/profile_function/analysis.py   # 表と図 → tables.json、doc/profile_function/fig/
typst compile --root . doc/profile_function/profile_function.typ
```

関連: `mensur/mouthpipe/`(`make_mouthpipe`・`compare_log_power`・`phi_family`・`hinge_family`)、
`mensur/bell/`(`compare_bell_forms`・`three_point_forms`・`bell03_phi.md`)、`impedance/mouthpipe/README.md`、`impedance/model202611/`。
