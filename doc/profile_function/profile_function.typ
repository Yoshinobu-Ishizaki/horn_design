// メンズール(bore profile)の関数族と傾き減衰量 Λ
// コンパイル(リポジトリのルートで): typst compile --root . doc/profile_function/profile_function.typ
// 数値と図は impedance/profile_function/(sweep.py → analysis.py)で作り直す。

#set document(title: "メンズールの関数族と傾き減衰量 Λ")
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
#let hd(..xs) = xs.pos().map(x => table.cell(fill: luma(235))[*#x*])
#let num(x, d) = str(calc.round(x, digits: d))

#align(center)[
  #text(size: 17pt, font: "IPAexGothic", weight: "bold")[メンズールの関数族と傾き減衰量 $Lambda$] \
  #v(0.2em)
  #text(size: 10.5pt)[逆べき型・log 型・指数型を 1 つの族として見る(ベルと吹込管)] \
  #v(0.3em)
  #text(size: 9pt)[horn_design — 2026-12-09]
]

#v(0.5em)

#block(fill: luma(245), inset: 8pt, radius: 3pt, width: 100%)[
  *要点*

  + ベルの逆べき型 $D(x) = a\/(x+b)^p + c$ を両端の径で書き直すと、$D = D_0 + (D_1 - D_0) thin phi_p (x\/L)$、
    $phi_p (u) = (1 - (1+k u)^(-p))\/(1 - (1+k)^(-p))$($k = L\/b$)になる。
    $p -> 0$ で log 型 $ln(1 + k u)\/ln(1+k)$、$p -> infinity$($p k$ 一定)で指数型 $(1 - e^(-kappa u))\/(1 - e^(-kappa))$ に収束し、
    $-1 < p < 0$ は吹込管の冪型、$p = -1$ は直線。これらは 1 つの族の点である(@sec-derive)。
  + 直線からの膨らみを表す指標として、傾きの減り方 $lambda = -phi''\/phi'$(*傾き減衰率*、数学では pre-Schwarzian 微分)を区間で積分した *傾き減衰量* $Lambda = integral_0^1 lambda dif u = ln(phi'(0)\/phi'(1))$ を導入する(単位 Np)。
    両端の傾きの比の対数で、径と長さの尺度によらず、膨らみの大きさ $h$(直線からのずれの最大)と $h approx Lambda\/8$ の関係にある。
    log 型の形のパラメータ $s = ln(1+k)$ と指数型の $kappa$ は、どちらも $Lambda$ そのもの(@sec-lambda)。
  + $Lambda$ を与えると $k = e^(Lambda\/(p+1)) - 1$ で、形は $(Lambda, p)$ で表せる:$Lambda$ は傾きの減衰の総量、$p$ はその配り方。
    $phi_p$ は「$-phi''\/phi'^m$ が一定」の形の族で $m = (p+2)\/(p+1)$。$p < -1$ まで許すと出口側に減衰を集めた形も入る(@sec-family)。
  + グラフを反対角線で折り返す双対は $Lambda$ と $h$ を保ち、$p$ を $1\/p$ に移す。log 型 ↔ 指数型、$p = -1\/2$ ↔ 2 次式、双曲線は自分自身(@sec-sym)。
  + 小さな $Lambda$ ではどの $p$ でも $phi approx u + Lambda/2 u(1-u)$。$p$ による違いは $Lambda^2$ の次数で、指数型との差は最大 $sqrt(3) Lambda^2 \/ (216 abs(p+1))$。
    吹込管($Lambda tilde 1.75$)で $p$ が効きにくく、ベル($Lambda approx 7.6$)で効く理由はこれ(@sec-small)。
  + 仮想のホルンでの入力インピーダンス:吹込管では $Lambda$ が主なつまみで、1 あたり Bb f' 約 +6 セント、低い倍音 約 −0.9 dB、高い倍音 約 +0.7 dB。
    同じ $Lambda$ でも $p$ で膨らみの位置が動き、高い倍音で最大 0.6 dB 違う。ベルでは同じ $Lambda$ で $p$ を変えるとリム(ベル出口)の角度が 37〜83° 動き、f' は基準から −65〜+60 セント動く(@sec-imp)。
]

= 逆べき型から $phi(u)$ へ <sec-derive>

== 逆べき型

ベルのメンズール(芯線に沿った径変化)を出口側から見たとき、その形は逆べき型で表現できる。
$x$ をリムから芯線に沿って測った長さ [mm]、$D$ を内径 [mm] として、逆べき型(オフセット付きの Bessel ホーン)は

$ D(x) = a/(x + b)^p + c quad (a > 0, thin b > 0, thin p > 0) $ <eq-power>

である。$x = -b$ で無限大、$x -> infinity$ で $c$ に近づき、$D'' = a p (p+1) (x+b)^(-p-2) > 0$ なので、区間のどこでも下に凸。
4 つのパラメータは、極の位置 $-b$、行き着く径 $c$、大きさ $a$、指数 $p$ で、ベルの区間 $[0, L]$ はこの曲線の一部を切り取ったもの。

== 両端の径で書き直す

区間の両端の径を $D_0 = D(0)$、$D_1 = D(L)$ とすると

$ D(x) - D_0 = a b^(-p) ((1 + x\/b)^(-p) - 1), quad D_1 - D_0 = a b^(-p) ((1 + L\/b)^(-p) - 1) $

で、比をとると $a$ と $c$ が消える。$u = x\/L$、$k = L\/b$ とおくと

$ D(x) = D_0 + (D_1 - D_0) thin phi_p (u), quad phi_p (u; k) = (1 - (1 + k u)^(-p))/(1 - (1 + k)^(-p)) $ <eq-phip>

となる。$phi_p (0) = 0$、$phi_p (1) = 1$ で、形は正規化した関数 $phi$ だけで決まる。
パラメータは $(a, b, c, p)$ から、両端の径 $(D_0, D_1)$ と形の 2 つ $(k, p)$ に置き換わった。
$phi_p$ は $u$ について増え、上に凸($phi_p'' < 0$)。ベル($D_1 < D_0$)ではリムの近くで急に細くなり、
$D_1 > D_0$ とすれば、同じ式で入口側から速く広がる中膨らみの吹込管(マウスピースの出口から太くなる)を表せる。

== $p$ の極限

*$p -> 0$(log 型)*。$(1 + k u)^(-p) = 1 - p ln(1 + k u) + O(p^2)$ なので

$ phi_0 (u) = lim_(p -> 0) phi_p (u) = ln(1 + k u)/ln(1 + k) $ <eq-log>

$D = D_0 + (D_1 - D_0) ln(1 + k u)\/ln(1+k)$ は $D = c' - a' ln(x + b)$ の形(log 型)。$s = ln(1 + k)$ とおけば
$phi_0 = ln(1 + (e^s - 1) u)\/s$ で、$s = 0$ が直線になる。

*$p -> infinity$(指数型)*。$p k = kappa$ を一定にして $p -> infinity$ とすると、$(1 + kappa u\/p)^(-p) -> e^(-kappa u)$ なので

$ phi_infinity (u) = (1 - e^(-kappa u))/(1 - e^(-kappa)) $ <eq-exp>

$D = c + A e^(-kappa x \/ L)$ の形(指数型)で、極 $-b = -L\/k$ は無限遠に去る。

*$p = 1$(双曲線)*。@eq-phip に $p = 1$ を入れると

$ phi_1 (u) = (1 - 1\/(1 + k u))/(1 - 1\/(1 + k)) = ((1 + k) u)/(1 + k u) $

で、$u$ の 1 次式どうしの比(1 次分数関数)になる。$phi_1 = (1+k)/k (1 - 1/(1 + k u))$ と書き直して移項すると

$ (u + 1/k) (phi_1 - (1 + 1/k)) = - (1 + k)/k^2 $ <eq-hyp>

となり、$(u - u_c)(phi - phi_c) = C$ の形の直角双曲線であることが分かる。

- *中心* は $(u_c, phi_c) = (-1\/k, thin 1 + 1\/k)$。
- *漸近線* は縦の $u = -1\/k$ と横の $phi = 1 + 1\/k$ で、直交する。縦の漸近線は元の式の極 $x = -b$($u = -b\/L = -1\/k$)、
  横の漸近線は $x -> infinity$ で行き着く径 $c$ にあたる。実際、元の式 $D = a\/(x + b) + c$ は $(x + b)(D - c) = a$ そのものである。
- $C = -(1+k)\/k^2 < 0$ なので、区間 $[0, 1]$ は中心の右下の枝の一部で、$u$ について増え、上に凸。
- $k$ が大きいほど中心は $(0, 1)$ に近づき、曲線は 2 本の漸近線に沿って角を回るように曲がる(膨らみが大きい)。$k -> 0$ では中心が遠ざかり、直線に近づく。
- 中心は反対角線 $u + phi = 1$ の上にあり($-1\/k + 1 + 1\/k = 1$)、直角双曲線はこの線について対称になる(@sec-sym の双対で自分自身に移る理由)。

*そのほか*。$-1 < p < 0$ は $D = a (x+b)^(p') + d$($p' = -p in (0, 1)$)の冪型で、
$k -> infinity$ で純粋な冪 $u^(p')$。$p = -1$ は $k$ によらず直線 $phi = u$。

#figure(
  table(
    columns: 4,
    align: (center, left, left, left),
    ..hd[$p$][名前][$phi(u)$][$D(x)$ の元の形],
    [$p > 0$], [逆べき型(Bessel ホーン)], [@eq-phip], [$a\/(x+b)^p + c$],
    [$1$], [双曲線], [$(1+k) u\/(1 + k u)$], [$a\/(x+b) + c$],
    [$-> 0$], [log 型], [$ln(1 + k u)\/ln(1+k)$], [$c - a ln(x+b)$],
    [$-> infinity$], [指数型], [$(1 - e^(-kappa u))\/(1 - e^(-kappa))$], [$c + a e^(-beta x)$],
    [$-1 < p < 0$], [冪型], [$((1+k u)^(-p) - 1)\/((1+k)^(-p) - 1)$], [$a (x+b)^(p') + d$],
    [$-1$], [直線], [$u$], [$a x + c$],
  ),
  caption: [逆べき型から得られる $phi_p$ の主なもの。],
) <tab-limits>

#figure(
  image("fig/types.png", width: 100%),
  caption: [$phi_p$ の類型。(a) $k$ = 10 で $p$ を変える:$p = -1$ の直線から、冪型、log 型、双曲線と、$p$ が大きいほど入口で急に立ち上がる。
    (b) $p k = kappa$ = 3 をそろえて $p$ を大きくすると、指数型(破線)に近づく。
    (c) 双曲線 $p = 1$ の全体(点線)と、区間 $[0, 1]$ の部分(実線)。破線が漸近線、点が中心で、中心は反対角線(黒の点線)の上にある。],
) <fig-types>

具体的な値の例として、ホルンのベルでは、リム $D_0$ = 300 mm から $L$ = 1450 mm で $D_1$ = 12 mm になる区間に、$p$ = 1.587、$k$ = 18.16 といった値を選べる
(必要なら、さらに 1 次の項と局所的な摂動を足して $D = D_0 + (D_1 - D_0 - q L) phi_p (u) + q L u + delta D(x)$ のように調整する)。
ホルンの吹込管では、マウスピースの出口の $D_0$ = 7.5 mm から $L$ = 450 mm で $D_1$ = 12 mm まで広げる区間に、log 型で $s$ = 1.75 といった値を選べる。
以下の数値例と @sec-imp の計算は、この 2 つを基準にする。

= 膨らみの指標:傾き減衰量 $Lambda$ <sec-lambda>

== 傾き減衰率 $lambda$

$phi(u) - u$ は直線のテーパーからのずれ(膨らみ)で、上に凸なら正。その最大値と、最大になる位置を

$ h = max_(0 <= u <= 1) (phi(u) - u), quad u_h = op("arg max")_(0 <= u <= 1) (phi(u) - u) $ <eq-h>

と書き、$h$ を *膨らみの大きさ*、$u_h$ を *膨らみの位置* と呼ぶ。径に直すと、直線のテーパーから最も離れるところ $x_h = L u_h$ での径の差が $(D_1 - D_0) thin h$ [mm] になる。
$h$ は形を見てすぐ分かる量だが、$phi$ を微分して最大を探さないと求まらず、関数形との関係も込み入っている。そこで、式で扱いやすい別の指標を作る。

上に凸な $phi$ では、傾き $phi'$ が入口から出口へ減っていき、
その減り方が膨らみを生む。減り方を $phi''$ そのもので測ると、傾き $phi'$ の大きさに引きずられる(傾きが大きいところでは、同じ割合で減っても $phi''$ が大きい)。
そこで、傾きに対する割合で減り方を測り、これを *傾き減衰率* と呼ぶ:

$ lambda(u) = - (phi''(u))/(phi'(u)) = - dif/(dif u) ln phi'(u) $ <eq-lamloc>

$lambda$ は「傾きが単位長さあたり何割減るか」で、$lambda$ が一定なら $phi' prop e^(-lambda u)$ と指数的に減る。
物理で振幅の減衰を $e^(-alpha x)$ と書くときの減衰定数 $alpha$ と同じ見方である。
$lambda >= 0$ がいたるところで成り立つことと、上に凸であることは同じ。

*数学での呼び名*。$f''\/f' = (ln f')'$ は、解析学では *pre-Schwarzian 微分* あるいは *非線形性*(nonlinearity)と呼ばれる量で、

- $f$ を $c_1 f + c_0$ に変えても(縦の伸縮と平行移動)変わらず、横の伸縮では全体が定数倍されるだけ、
- $f$ が 1 次式(直線)のとき、そのときに限り 0、

という性質を持つ。つまり「直線からどれだけ外れているか」だけを測る量で、膨らみの指標の土台に向いている。
この文書では、メンズールでの意味が分かりやすいように「傾き減衰率」と呼ぶ。

*幾何学の曲率との違い*。$lambda$ は幾何学でいう曲率ではない。グラフ $y = f(x)$ の曲率は

$ kappa_"geo" = (f'')/(1 + f'^2)^(3\/2) $

で、接線の向きが弧長あたりに回る角度を表す。この値は縦軸と横軸の目盛りの比で変わるので、径(数 mm〜数百 mm)と長さ(数百 mm)の比が大きく違う
吹込管とベルを、同じ尺度で比べることができない。2 つの間には
$kappa_"geo" = -lambda thin phi' \/ (1 + phi'^2)^(3\/2)$ の関係があり、同じ $phi''$ を傾きで割るか、$(1 + phi'^2)^(3\/2)$ で割るかの違いである。

== 傾き減衰量 $Lambda$

$lambda$ を区間で積分したもの(区間の長さが 1 なので平均でもある)を *傾き減衰量* と呼ぶ:

$ Lambda = integral_0^1 lambda(u) dif u = ln (phi'(0))/(phi'(1)) = ln (D'(0))/(D'(L)) $ <eq-lambda>

両端の傾きの比の自然対数なので、単位を付けるなら Np(ネーパ)である#footnote[ネーパ(neper、記号 Np)は、2 つの量の比を自然対数で表す無次元の単位で、名前は対数を考案した J. Napier にちなむ。音響や電気通信の伝送線路の理論で、振幅の減衰を $e^(-alpha x)$ と書いたときの減衰定数 $alpha$ の単位(Np/m)として使われる。振幅の比で 1 Np $= 20 \/ ln 10$ dB $approx 8.686$ dB。ここでは「傾きの比の自然対数」であることを示すために借りている。]。$Lambda$ には次の性質があり、膨らみの指標として使える。

1. *両端の傾きだけで決まる*。$D$ を定数倍しても、$x$ を伸縮しても変わらない。吹込管にもベルにも同じ尺度で使える。
2. *符号が膨らみの向き*。直線で 0、上に凸で正、下に凸で負。直線の中点について裏返す($1 - phi(1-u)$)と $Lambda -> -Lambda$。
3. *膨らみの大きさ $h$(@eq-h)に比例する*。@sec-small で示すとおり、小さな $Lambda$ ではどの $p$ でも $h approx Lambda\/8$。
   たとえば $D_0$ = 7.5 mm から $D_1$ = 12 mm に広がる吹込管で $Lambda$ = 1 なら、直線のテーパーから最大で約 $4.5 times 1\/8 approx 0.56$ mm 太い。
4. *log 型・指数型の形のパラメータそのもの*。log 型 @eq-log では $phi'(0)\/phi'(1) = 1 + k$ なので $Lambda = ln(1+k) = s$。指数型 @eq-exp では $Lambda = kappa$。

== $lambda$ から $phi$ を作る

@eq-lamloc を積分すると $phi' = C exp(-integral_0^u lambda)$ で、$phi(1) = 1$ から $C$ が決まる:

$ phi(u) = (integral_0^u e^(-Lambda_c (t)) dif t)/(integral_0^1 e^(-Lambda_c (t)) dif t), quad Lambda_c (u) = integral_0^u lambda(t) dif t $ <eq-recon>

つまり単調な $phi$ と関数 $lambda(u)$ は一対一に対応する。*関数形を選ぶことは、傾き減衰率 $lambda$ を区間にどう配るかを選ぶこと* で、
$Lambda$ はその総量、配り方は $lambda\/Lambda$ の形が決める。$Lambda$ が同じでも、減衰を入口に集める形、ならす形、出口に集める形がある(@fig-phi)。

= $phi_p$ 族を $(Lambda, p)$ で表す <sec-family>

== $lambda$ と $Lambda$

@eq-phip から $phi_p' prop (1 + k u)^(-(p+1))$ なので

$ lambda(u) = ((p+1) k)/(1 + k u), quad Lambda = (p+1) ln(1+k), quad k = e^(Lambda\/(p+1)) - 1 $ <eq-lamk>

で、*$Lambda$ を与えれば $k$ は閉じた形で決まる*。そこで形を $(Lambda, p)$ で表す。

- $p > -1$ では $lambda$ は入口($u = 0$)で大きく、出口へ減る。$p$ が大きいほどならされ、$p -> infinity$(指数型)で一定 $lambda = Lambda$ になる。
  $Lambda$ を一定にした $p -> infinity$ では $k approx Lambda\/(p+1) -> 0$、$p k -> Lambda = kappa$ で、@eq-exp と一致する。
- $p < -1$ も @eq-phip のまま使え、$Lambda > 0$ なら $-1 < k < 0$ になり、$lambda$ は出口に向かって増える(減衰を出口に集める)。
  $p = -2$ は 2 次式 $phi = ((1 + k u)^2 - 1)\/((1+k)^2 - 1)$($phi''$ が一定)、$p -> -infinity$ では再び指数型。
- $p -> -1$ では、$Lambda$ を保つと減衰が端の 1 点に集まり、形は直線(端に角がある)に近づく。

== $-phi''\/phi'^m$ が一定の族

log 型では $-phi''\/phi'^2$ が、指数型では $-phi''\/phi'$ が一定になる。一般に

$ -phi'' = c thin phi'^m quad (c "は定数") $ <eq-ode>

を解くと、$g = phi'$ について $g^(1-m)$ が $u$ の 1 次式になり、$phi'$ が $(1 + k u)^(-(p+1))$ の形、すなわち @eq-phip の $phi_p$ になる。指数の関係は

$ m = (p+2)/(p+1) $

で、$m = 2$ が log 型、$m = 3\/2$ が双曲線、$m = 1$ が指数型、$m = 0$ が 2 次式。逆べき型から出発した族は、この微分方程式の解全体と一致する。
両端の 2 階微分の比は $phi''(0)\/phi''(1) = e^(m Lambda)$ で、$Lambda$ をそろえると $m$ だけで決まる。

#figure(
  image("fig/phi_lambda.png", width: 100%),
  caption: [$Lambda$ をそろえた $phi_p$。左: 吹込管の $Lambda$ = 1.75、右: ベルの $Lambda$ = 7.64。上は形(左は直線からのずれ $phi - u$)、下は $lambda(u)$。
    $p > -1$ は減衰が入口($u = 0$)に寄り、$p$ が大きいほどならされ、指数型で一定、$p < -1$(2 次式、$p = -4$)では出口に寄る。],
) <fig-phi>

= 対称性:裏返しと双対 <sec-sym>

== 裏返し

グラフを直線 $phi = u$ の中点 $(1\/2, 1\/2)$ について点対称に裏返す。点 $(u, phi)$ は $(1 - u, 1 - phi)$ に移るので、裏返した関数は

$ phi^*(u) = 1 - phi(1 - u) $

で、$phi^*(0) = 0$、$phi^*(1) = 1$ を満たす。$phi^*' (u) = phi'(1-u)$、$phi^*'' (u) = -phi''(1-u)$ なので、傾き減衰率は

$ lambda^*(u) = -(phi^*'' (u))/(phi^*' (u)) = (phi''(1-u))/(phi'(1-u)) = -lambda(1 - u) $

と、左右が反転して符号が変わる。積分すると $Lambda^* = -Lambda$ で、上に凸と下に凸が入れ替わる。

$phi_p$ に当てはめる。$A = 1 - (1+k)^(-p)$ とおくと

$ 1 - phi_p (1 - u; k) = (A - 1 + (1 + k - k u)^(-p))/A = ((1 + k - k u)^(-p) - (1+k)^(-p))/A $

分子は $(1+k)^(-p)$ でくくれて、$1 + k - k u = (1+k)(1 + k' u)$、$k' = -k\/(1+k)$ と書けるから

$ (1 + k - k u)^(-p) - (1+k)^(-p) = (1+k)^(-p) ((1 + k' u)^(-p) - 1) $

分母は、$1 + k' = 1\/(1+k)$ より $(1+k)^p A = (1+k)^p - 1 = (1 + k')^(-p) - 1$。2 つを合わせると

$ 1 - phi_p (1 - u; k) = ((1 + k' u)^(-p) - 1)/((1 + k')^(-p) - 1) = (1 - (1 + k' u)^(-p))/(1 - (1 + k')^(-p)) = phi_p (u; k'), quad k' = -k/(1+k) $ <eq-flip>

となり、裏返しても同じ $p$ の $phi_p$ に戻る(族が裏返しについて閉じている)。$k > 0$ なら $-1 < k' < 0$ で、
$Lambda' = (p+1) ln(1 + k') = -(p+1) ln(1+k) = -Lambda$ と、上の一般の結果と一致する。
$p -> 0$ の log 型では $s = ln(1+k) -> -s$、指数型では $kappa -> -kappa$ になる。

== 双対(反対角線についての折り返し)

*変換の定義*。グラフを反対角線 $u + phi = 1$ について折り返す。この線について鏡映すると、点 $(u, phi)$ は $(1 - phi, thin 1 - u)$ に移る。
元のグラフの点 $(t, phi(t))$ は $(1 - phi(t), thin 1 - t)$ に移るので、折り返した関数 $psi$ は $psi(1 - phi(t)) = 1 - t$ を満たす。
$u = 1 - phi(t)$ とおけば $t = phi^(-1)(1 - u)$ だから

$ psi(u) = cal(R)[phi](u) = 1 - phi^(-1)(1 - u) $ <eq-dual>

となる。$psi(0) = 1 - phi^(-1)(1) = 0$、$psi(1) = 1 - phi^(-1)(0) = 1$ で、$psi$ も単調に増える正規化した関数である。
2 回折り返すと元に戻る($cal(R)[cal(R)[phi]] = phi$)。

*微分*。以下 $t = phi^(-1)(1 - u)$ とする。$phi(t) = 1 - u$ を $u$ で微分すると $phi'(t) thin dif t\/dif u = -1$、すなわち $dif t\/dif u = -1\/phi'(t)$。これを使うと

$ psi'(u) = - (dif t)/(dif u) = 1/(phi'(t)), quad
  psi''(u) = dif/(dif u) 1/(phi'(t)) = - (phi''(t))/(phi'(t)^2) (dif t)/(dif u) = (phi''(t))/(phi'(t)^3) $

$phi' > 0$ なので $psi''$ と $phi''$ は同符号で、*上に凸は上に凸に移る*(裏返しとの違い)。

*$lambda$ と $mu$ の入れ替え*。$mu = -phi''\/phi'^2$ とおく。上の式から

$ lambda_psi (u) = - (psi'')/(psi') = - (phi''(t))/(phi'(t)^2) = mu_phi (t), quad
  mu_psi (u) = - (psi'')/(psi'^2) = - (phi''(t))/(phi'(t)) = lambda_phi (t) $ <eq-dualswap>

で、*双対は傾き減衰率 $lambda$ と $mu$ を入れ替える*(位置は $u <-> t = phi^(-1)(1-u)$ で対応する)。

*$Lambda$ は変わらない*。両端の傾きは $psi'(0) = 1\/phi'(1)$、$psi'(1) = 1\/phi'(0)$ なので

$ Lambda_psi = ln (psi'(0))/(psi'(1)) = ln (phi'(0))/(phi'(1)) = Lambda_phi $

積分で確かめると、$u = 1 - phi(t)$、$dif u = -phi'(t) dif t$($u: 0 -> 1$ で $t: 1 -> 0$)から
$Lambda_psi = integral_0^1 mu_phi (t) phi'(t) dif t = integral_0^1 (-phi''\/phi') dif t = Lambda_phi$ と同じ結果になる。

*$phi_p$ 族の中での行き先*。$phi$ が @eq-ode の $-phi'' = c thin phi'^m$ を満たすとき、

$ -psi'' = -(phi'')/(phi'^3) = c thin phi'^(m-3) = c thin psi'^(3-m) $

($psi' = 1\/phi'$ を使った)で、$psi$ は指数 $3 - m$ の同じ形の方程式を満たす。$m = (p+2)\/(p+1)$ を $3 - m$ に移す $p'$ を求めると

$ (p' + 2)/(p' + 1) = 3 - (p+2)/(p+1) = (2p + 1)/(p + 1)
  quad <==> quad 1 + 1/(p'+1) = 2 - 1/(p+1)
  quad <==> quad 1/(p' + 1) = p/(p + 1)
  quad <==> quad p' = 1/p $

$m$ を決めると、正規化した解は 1 つのパラメータ($k$)だけを持ち、それは $Lambda$ で決まる(@eq-lamk)。$Lambda$ は保たれるので

$ cal(R)[phi_p (dot; Lambda)] = phi_(1\/p) (dot; Lambda) $ <eq-dualp>

となる。$p = 0$(log 型、$m = 2$)は $p = infinity$(指数型、$m = 1$)に、$p = 1$(双曲線、$m = 3\/2$)は自分自身に移る。
双曲線が自分自身に移るのは、@sec-derive で見たとおり、直角双曲線の中心が反対角線の上にあり、この線について対称だからである。

*膨らみ*。グラフ上の点から直線 $phi = u$ までの距離は $(phi - u)\/sqrt(2)$ で、直線 $phi = u$ は反対角線と直交して交わるので、
反対角線についての折り返しで自分自身に移り、点からこの直線までの距離も変わらない。したがって膨らみの大きさは保たれ($h_psi = h_phi$)、
最大になる点 $(u_h, phi(u_h)) = (u_h, u_h + h)$ は $(1 - u_h - h, thin 1 - u_h)$ に移るので、膨らみの位置は

$ u_h^psi = 1 - u_h - h $

になる。たとえば $Lambda$ = 1.75 の log 型は $u_h$ = 0.361、$h$ = 0.210 なので、双対の指数型は $u_h$ = 1 − 0.361 − 0.210 = 0.429(@tab-shape と一致)。
*双対の組は $Lambda$ と膨らみ $h$ が同じで、膨らみの位置 $u_h$ だけが違う*。

#figure(
  table(
    columns: 4,
    ..hd[$p$][$1\/p$][組][性質],
    [$0$(log)], [$infinity$(指数)], [log ↔ 指数], [$mu$ が一定 ↔ $lambda$ が一定],
    [$-1\/2$], [$-2$(2 次式)], [入口に集中 ↔ 出口に集中], [$m = 3$ ↔ $m = 0$],
    [$1$(双曲線)], [$1$], [自分自身], [$m = 3\/2$],
    [$2$], [$1\/2$], [], [$m = 4\/3$ ↔ $m = 5\/3$],
  ),
  caption: [双対の組。数値で確かめた(付録、差は $10^(-10)$ 程度)。],
)

#figure(
  image("fig/dual.png", width: 100%),
  caption: [双対の組($Lambda$ = 3)。実線と破線が組。左の点線が反対角線。中と右で $lambda$ と $mu$ が入れ替わる。],
) <fig-dual>

裏返しと双対を合わせると逆関数($u$ と $phi$ の入れ替え)になり、$(Lambda, p) -> (-Lambda, 1\/p)$。

= 小さな $Lambda$ での展開 <sec-small>

$Lambda$ が小さいときに、傾き減衰率 $lambda(u)$ がどう振る舞うかを調べる。$p$ を固定して $a = p + 1$ とおくと、@eq-lamk は

$ lambda(u) = (a k)/(1 + k u), quad k = e^(Lambda\/a) - 1 $

である。$Lambda -> 0$ で $k -> 0$ なので、それぞれを $Lambda$ のべきで展開する。まず $k$ は、指数関数の展開 $e^z = 1 + z + z^2\/2 + O(z^3)$ から

$ k = Lambda/a + Lambda^2/(2a^2) + O(Lambda^3), quad
  a k = Lambda + Lambda^2/(2a) + O(Lambda^3) $

次に分母は $k u$ が小さいので $1\/(1 + k u) = 1 - k u + O(k^2)$ で、$k u = Lambda u\/a + O(Lambda^2)$ だから

$ 1/(1 + k u) = 1 - (Lambda u)/a + O(Lambda^2) $

2 つを掛けて、$Lambda^2$ までの項を残すと

$ lambda(u) = (Lambda + Lambda^2/(2a)) (1 - (Lambda u)/a) + O(Lambda^3)
  = Lambda + Lambda^2/(2a) - (Lambda^2 u)/a + O(Lambda^3) $

すなわち

$ lambda(u) = Lambda + Lambda^2/(p+1) (1/2 - u) + O(Lambda^3) $ <eq-lamexp>

となる。$integral_0^1 (1\/2 - u) dif u = 0$ なので、右辺を積分すると確かに $Lambda$ に戻る(2 次の項は平均を変えず、配り方だけを変える)。
指数型($p -> infinity$)では 2 次の項が消え、$lambda = Lambda$ が厳密に成り立つことと合う。

この式から、*1 次ではどの $p$ でも $lambda = Lambda$(一定)* で、$p$ は 2 次の「傾き」$1\/(p+1)$ として初めて出る。
$p > -1$ なら入口側($u < 1\/2$)で $lambda$ が平均より大きく、$p < -1$ なら出口側で大きい。これを @eq-recon に入れると

$ phi_p (u) = u + Lambda/2 u(1-u) + (dots.c)_(p "によらない") + Lambda^2/(12(p+1)) u(1-u)(1-2u) + O(Lambda^3) $ <eq-expand>

1. *膨らみ* $h = max(phi - u)$ は $u = 1\/2$ の近くで $h = Lambda\/8 + O(Lambda^3)$。裏返しで $h(-Lambda) = -h(Lambda)$ なので偶数次の項はない。
   吹込管なら $h_"mm" approx (D_1 - D_0) Lambda \/ 8$:@sec-imp の log 型で $Lambda$ = 0.5 なら予測 0.281 mm、実際 0.280 mm。
2. *$p$ による形の差* は $u(1-u)(1-2u)$ の形(膨らみの位置を入口・出口へずらす)で、指数型との差の最大は
   $ max abs(phi_p - phi_infinity) approx sqrt(3) / 216 thin Lambda^2 / abs(p+1) $ <eq-c2>
   $Lambda$ = 0.01 で数値との比は 1.001〜1.007(付録)。
3. *吹込管とベルの違い*:吹込管の $Lambda tilde 1.75$ では log 型と指数型の差は $phi$ で約 0.025、径で約 0.1 mm。
   ベルの $Lambda approx 7.6$ では差は $Lambda^2$ に比例して約 20 倍になり、$phi$ で 0.3 を超える(@fig-scaling)。
   このため、両端と途中の 1 点の 3 点を通す条件では、吹込管なら $p$ を変えても形はほとんど同じだが、ベルでは $p$ で形が大きく変わり、リムの角度などもう 1 つの条件が要る。

#figure(
  image("fig/scaling.png", width: 100%),
  caption: [左: 指数型との差の最大(実線)と 2 次の近似 @eq-c2(破線)。$Lambda lt.tilde 1$ でよく合い、$Lambda^2$ に比例する。
    右: 膨らみ $h$。$Lambda lt.tilde 1$ ではどの $p$ でも $Lambda\/8$ に乗り、大きな $Lambda$ で $p$ ごとに分かれる。$p = -1\/2$ と 2 次式、log と指数は双対で同じ $h$。],
) <fig-scaling>

= 形の特徴量の表 <sec-table>

#figure(
  table(
    columns: 10,
    align: (center, left) + (right,) * 8,
    ..hd[$Lambda$][名前][$p$][$m$][$k$][$phi'(0)$][$phi'(1)$][$h$][$Lambda\/8$][$u_h$],
    ..tj.shape.flatten(),
  ),
  caption: [$Lambda$ をそろえた $phi_p$ の特徴量。$h, u_h$ は $phi - u$ の最大とその位置。
    $Lambda$ = 1.75 では $h$ は $Lambda\/8$ = 0.219 に近く、$p$ による差は膨らみの位置 $u_h$ に出る。双対の組(log と指数、$p = -0.5$ と 2 次式)は $h$ が同じで $u_h$ が違う。],
) <tab-shape>

= 入力インピーダンス <sec-imp>

== 計算の条件

仮想のホルン(F/B♭ のダブルホルン)のメンズールで、吹込管またはベルの $phi$ だけを替えて入力インピーダンスを計算し、ピークの高さと音程を比べる。
メンズールを短い円錐の区間の連なりで表し、各区間をつないだ管の入力インピーダンスを求め、そのピークの周波数と高さを読む。

- 構成はマウスピース、吹込管、⌀12 を主とする管(抜差管・バルブの部分)、ベル。Bb 管の全長は 2756.0 mm。
- F 管は、Bb 管の途中に F 用の迂回管(主に ⌀12、長さ #num(tj.f_detour, 1) mm)を足したもの。
- 右手補正(挿入深さ 220 mm)はベル側だけに掛ける。0〜1500 Hz、24 ℃、a' = 442 Hz。
- 吹込管は $D = 7.5 + 4.5 thin phi(u)$、$u$ = マウスピースの出口からの長さ/450、その先 ⌀12。
- ベルは 1 次の項と摂動を残して $phi_p$ だけを替える。リムの径 300 と ⌀12 になる位置 1450 は変えない。
- 全長と F 迂回路は変えない(音程の合わせ直しはしない)。

基準(@sec-derive の例の吹込管 log 型 $Lambda$ = 1.75 とベル $p$ = 1.587、$k$ = 18.16)は Bb 管の f'(第6倍音)が #num(tj.base.Bb.ref_cents, 1) セント・#num(tj.base.Bb.ref_dB, 2) dB、
F 管の f'(第8倍音)が #num(tj.base.F.ref_cents, 1) セント・#num(tj.base.F.ref_dB, 2) dB。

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
   分かれ目は約 350 Hz(Bb の第6・F の第8)で、倍音の番号ではなく周波数で効く。
2. *$Lambda$ をそろえても、$p$ で 0.6 dB 程度違う*(組 b)。$Lambda$ = 1.75 で、双曲線は log 型とほぼ同じ(0.1 dB 以内)、
   指数型は高い倍音が −0.28 dB、2 次式は低い倍音 +0.37・高い倍音 −0.64 dB、f' −4.3 セント。$Lambda$ = 3 では差がさらに開く。
3. *$h$ をそろえても違いは残り、膨らみの位置 $x_h$ の順に並ぶ*(組 c)。Bb 管の高い倍音は
   $x_h$ = 130($p = -0.5$)+0.21、162(log)0、178(双曲線)−0.14、193(指数)−0.28、225(2 次式)−0.54 dB で、約 −0.008 dB/mm。
   f' も同じ順に +0.5 → −2.9 セント。膨らみが出口側にあるほど高い倍音が下がる。
4. 双対の組(log と指数、$p = -0.5$ と 2 次式)は $Lambda$ と $h$ が同じで $x_h$ だけが違う。その差が、そのまま音響の差になる。
   したがって吹込管の形は、膨らみの大きさ $Lambda$ と、その位置を決める $p$ の 2 つで評価するのがよい。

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
  caption: [ベルの $phi_p$ を替えたときの差(基準: @sec-derive の例のベル、$p$ = 1.587、$Lambda$ = 7.639)。組 d: $Lambda$ をそろえて $p$ を変える、e: $p$ = 1.587 で $Lambda$ を ±10 %。
    $Lambda_D = ln(D'(0)\/D'(L))$ は 1 次の項と摂動を含めた径そのものの値。リムはリムの開き角。],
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
  [音響への効き], [$Lambda$:1 あたり f' 約 +6 セント、低い倍音 −0.9 dB、高い倍音 +0.7 dB。$p$(膨らみの位置):高い倍音で ±0.6 dB 程度], [$p$ でも $Lambda$ でも f' が数十〜百セント動く],
  [扱いやすい表し方], [$(Lambda, p)$、または $(h, x_h)$], [$(Lambda, p)$ ↔ リムの角度と喉の形],
)

- ベルの逆べき型を両端の径で書き直した $phi_p$ は、log 型($p -> 0$)・指数型($p -> infinity$)・冪型($-1 < p < 0$)・直線($p = -1$)を含む 1 つの族で、
  「$-phi''\/phi'^m$ が一定」の形の全体と一致する。
- 関数形の選択は「傾き減衰率 $lambda(u)$ の配り方」の選択で、$phi_p$ 族は配り方を 1 パラメータ $p$ で動かす族。
  $Lambda$ は傾きの減衰の総量で、膨らみの大きさの指標になる($h approx Lambda\/8$)。
- log 型($mu$ 一定)と指数型($lambda$ 一定)は双対で、双曲線はその真ん中(自分自身に双対)。$p < -1$ を許せば、出口に減衰を集めた上に凸の形(2 次式など)も同じ式で作れる。
- 3 点を通す条件で吹込管では $p$ が効かず、ベルでは効くことは、@eq-expand の $Lambda^2\/(p+1)$ の大きさで説明できる。

== 残っていること

- 吹込管の $(Lambda, p)$ の選び方:$Lambda$ で低い倍音と高い倍音の配分を決め、$p$(膨らみの位置)で高い倍音を微調整する、という使い方を、全長を合わせ直したうえで確かめる。
- ベルの $(Lambda, p)$ と設計の条件(リムの角度・途中の径)の対応表。双対 $p <-> 1\/p$ がベルの設計で意味を持つか。
- 音響の側からの量(Webster の $D''\/D$ など)と $lambda$ の関係。

#pagebreak()

#heading(numbering: none)[付録 数値での確認]

式の確認(差の最大、または比 − 1)。

#table(
  columns: 2,
  align: (left, right),
  ..hd[式][値],
  ..tj.checks.flatten(),
)

2 次の近似 @eq-c2 と数値の比($Lambda$ = 0.01):
#tj.ratio.pairs().map(((k, v)) => [#k: #str(calc.round(v, digits: 4))]).join([、])。

計算の作り直し方(リポジトリのルートで):

```
uv run python impedance/profile_function/families.py   # 式の確認
uv run python impedance/profile_function/sweep.py      # インピーダンス(約 30 秒)
uv run python impedance/profile_function/analysis.py   # 表と図
typst compile --root . doc/profile_function/profile_function.typ
```
