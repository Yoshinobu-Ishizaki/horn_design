// Bore profile functions and the slope decay Λ (English version of profile_function.typ)
// Compile from the repository root: typst compile --root . doc/profile_function/profile_function_en.typ
// Numbers and figures are rebuilt in impedance/profile_function/ (sweep.py -> analysis.py); English figures are in fig_en/.

#set document(title: "Bore Profile Functions and the Slope Decay Λ", author: "Yoshinobu Ishizaki")
#set page(paper: "a4", margin: (x: 20mm, y: 22mm), numbering: "1")
#set text(font: "New Computer Modern", size: 10pt, lang: "en")
#set par(justify: true, leading: 0.65em, first-line-indent: 0em, spacing: 1.0em)
#set heading(numbering: "1.1")
#show heading.where(level: 1): it => { v(0.6em); it; v(0.3em) }
#set math.equation(numbering: "(1)")
#show figure.caption: set text(size: 9pt)
#set table(stroke: 0.4pt + luma(160), inset: (x: 4pt, y: 3pt))
#show table: set text(size: 8pt)

#let tj = json("../../impedance/profile_function/tables.json")
#let hd(..xs) = xs.pos().map(x => table.cell(fill: luma(235))[*#x*])
#let num(x, d) = str(calc.round(x, digits: d))
#let en(x) = if type(x) == str { x.replace("比較の相手", "reference").replace("(基準)", " (base)").replace("なし", "none") } else { x }

#align(center)[
  #text(size: 17pt, weight: "bold")[Bore Profile Functions and the Slope Decay $Lambda$] \
  #v(0.2em)
  #text(size: 10.5pt)[The inverse-power, log and exponential profiles as one family (bell and mouthpipe)] \
  #v(0.3em)
  #text(size: 10pt)[Yoshinobu Ishizaki] \
  #text(size: 8.5pt)[Writing and computation assisted by Claude (Anthropic, Claude Opus 5.5)] \
  #v(0.2em)
  #text(size: 9pt)[2026-12-10]
]

#v(0.5em)

#block(fill: luma(245), inset: 8pt, radius: 3pt, width: 100%)[
  *Summary*

  + Rewriting the inverse-power bell profile $D(x) = a\/(x+b)^p + c$ in terms of the diameters at both ends gives $D = D_0 + (D_1 - D_0) thin phi_p (x\/L)$ with
    $phi_p (u) = (1 - (1+k u)^(-p))\/(1 - (1+k)^(-p))$ ($k = L\/b$).
    As $p -> 0$ it tends to the log form $ln(1 + k u)\/ln(1+k)$, and as $p -> infinity$ (with $p k$ fixed) to the exponential form $(1 - e^(-kappa u))\/(1 - e^(-kappa))$;
    $-1 < p < 0$ is the power form used for mouthpipes, and $p = -1$ is a straight line. All of these are points of one family (@sec-derive).
  + As a measure of the bulge away from a straight taper, we introduce the *slope decay* $Lambda = integral_0^1 lambda dif u = ln(phi'(0)\/phi'(1))$ (in Np),
    the integral of the *slope decay rate* $lambda = -phi''\/phi'$ (the pre-Schwarzian derivative in mathematics).
    It is the log of the ratio of the end slopes, independent of the scales of diameter and length, and relates to the bulge size $h$ (the largest deviation from the straight line) by $h approx Lambda\/8$.
    The shape parameter $s = ln(1+k)$ of the log form and $kappa$ of the exponential form are both exactly $Lambda$ (@sec-lambda).
  + Given $Lambda$, $k = e^(Lambda\/(p+1)) - 1$, so a shape is described by $(Lambda, p)$: $Lambda$ is the total slope decay and $p$ is how it is distributed.
    $phi_p$ is the family of shapes with constant $-phi''\/phi'^m$, $m = (p+2)\/(p+1)$. Allowing $p < -1$ adds shapes whose decay is concentrated at the exit (@sec-family).
  + The duality that reflects the graph across the anti-diagonal keeps $Lambda$ and $h$ and maps $p$ to $1\/p$: log ↔ exponential, $p = -1\/2$ ↔ quadratic, and the hyperbola is self-dual (@sec-sym).
  + For small $Lambda$, $phi approx u + Lambda/2 u(1-u)$ for every $p$. The effect of $p$ is of order $Lambda^2$; the largest difference from the exponential form is $sqrt(3) Lambda^2 \/ (216 abs(p+1))$.
    This is why $p$ matters little for a mouthpipe ($Lambda tilde 1.75$) and a lot for a bell ($Lambda approx 7.6$) (@sec-small).
  + Input impedance of the Bb horn of a virtual horn: for the mouthpipe, the bulge $Lambda$ away from a straight taper is the main control; per unit $Lambda$, f' rises by about 6.5 cents, low partials drop by about 1 dB and middle partials rise by about 0.7 dB.
    At equal $Lambda$, $p$ moves the bulge and changes the middle partials by up to 0.6 dB. For the bell, changing $p$ at equal $Lambda$ moves the rim (bell exit) angle over 37–83° and f' by −55 to +56 cents from the base (@sec-imp).
  + The horn function of the Webster equation is $U = D''\/D = -(lambda\/L)(D'\/D)$, so the slope decay rate $lambda$ links directly to the acoustic potential (zero for a cone).
    For the bell, $p$ sets the height of the barrier at the rim and the position of the turning points, which explains the trends of pitch and peak height (@sec-webster).
    The pitch change caused by bulging the mouthpipe is predicted within 1–2 cents by an area perturbation (Rayleigh quotient); f' rises because the bulge lies on the particle-velocity-antinode side of f' (@sec-perturb).
]

= From the inverse-power form to $phi(u)$ <sec-derive>

== The inverse-power form

Seen from the exit side, the bore profile of a bell (its diameter along the centerline) can be expressed in an inverse-power form.
With $x$ the length along the centerline measured from the rim [mm] and $D$ the inner diameter [mm], the inverse-power form (a Bessel horn with an offset) is

$ D(x) = a/(x + b)^p + c quad (a > 0, thin b > 0, thin p > 0) $ <eq-power>

It is infinite at $x = -b$ and tends to $c$ as $x -> infinity$; since $D'' = a p (p+1) (x+b)^(-p-2) > 0$, it is convex everywhere.
The four parameters are the pole position $-b$, the limiting diameter $c$, the magnitude $a$ and the exponent $p$, and the bell interval $[0, L]$ is a piece cut out of this curve.

== Rewriting in terms of the end diameters

With the diameters at the ends of the interval $D_0 = D(0)$ and $D_1 = D(L)$,

$ D(x) - D_0 = a b^(-p) ((1 + x\/b)^(-p) - 1), quad D_1 - D_0 = a b^(-p) ((1 + L\/b)^(-p) - 1) $

and taking the ratio removes $a$ and $c$. With $u = x\/L$ and $k = L\/b$,

$ D(x) = D_0 + (D_1 - D_0) thin phi_p (u), quad phi_p (u; k) = (1 - (1 + k u)^(-p))/(1 - (1 + k)^(-p)) $ <eq-phip>

Here $phi_p (0) = 0$ and $phi_p (1) = 1$, and the shape is fixed by the normalized function $phi$ alone.
The parameters $(a, b, c, p)$ are replaced by the end diameters $(D_0, D_1)$ and two shape parameters $(k, p)$.
For $k > 0$ and $p > -1$, $phi_p$ increases in $u$ and is concave ($phi_p'' < 0$). For a bell ($D_1 < D_0$) the diameter drops quickly near the rim;
with $D_1 > D_0$ the same formula describes a mouthpipe (widening from the mouthpiece exit) that opens quickly at the entry and bulges in the middle.

== Limits in $p$

*$p -> 0$ (log form).* Since $(1 + k u)^(-p) = 1 - p ln(1 + k u) + O(p^2)$,

$ phi_0 (u) = lim_(p -> 0) phi_p (u) = ln(1 + k u)/ln(1 + k) $ <eq-log>

$D = D_0 + (D_1 - D_0) ln(1 + k u)\/ln(1+k)$ is of the form $D = c' - a' ln(x + b)$ (log form). With $s = ln(1 + k)$,
$phi_0 = ln(1 + (e^s - 1) u)\/s$, and $s = 0$ is the straight line.

*$p -> infinity$ (exponential form).* Holding $p k = kappa$ fixed as $p -> infinity$, $(1 + kappa u\/p)^(-p) -> e^(-kappa u)$, so

$ phi_infinity (u) = (1 - e^(-kappa u))/(1 - e^(-kappa)) $ <eq-exp>

This is of the form $D = c + A e^(-kappa x \/ L)$ (exponential form), and the pole $-b = -L\/k$ moves off to infinity.

*$p = 1$ (hyperbola).* Putting $p = 1$ in @eq-phip,

$ phi_1 (u) = (1 - 1\/(1 + k u))/(1 - 1\/(1 + k)) = ((1 + k) u)/(1 + k u) $

a ratio of two linear functions of $u$ (a linear fractional function). Rewriting $phi_1 = (1+k)/k (1 - 1/(1 + k u))$ and rearranging gives

$ (u + 1/k) (phi_1 - (1 + 1/k)) = - (1 + k)/k^2 $ <eq-hyp>

which shows that it is a rectangular hyperbola of the form $(u - u_c)(phi - phi_c) = C$.

- The *center* is $(u_c, phi_c) = (-1\/k, thin 1 + 1\/k)$.
- The *asymptotes* are the vertical line $u = -1\/k$ and the horizontal line $phi = 1 + 1\/k$, perpendicular to each other. The vertical asymptote is the pole $x = -b$ of the original formula ($u = -b\/L = -1\/k$),
  and the horizontal one is the limiting diameter $c$ as $x -> infinity$. Indeed, the original formula $D = a\/(x + b) + c$ is itself $(x + b)(D - c) = a$.
- Since $C = -(1+k)\/k^2 < 0$, the interval $[0, 1]$ lies on the branch to the lower right of the center; it increases in $u$ and is concave.
- The larger $k$, the closer the center comes to $(0, 1)$ and the more sharply the curve turns the corner along the two asymptotes (a larger bulge). As $k -> 0$ the center moves away and the curve approaches a straight line.
- The center lies on the anti-diagonal $u + phi = 1$ ($-1\/k + 1 + 1\/k = 1$), and the rectangular hyperbola is symmetric about this line (the reason it is self-dual under the duality of @sec-sym).

*Others.* $-1 < p < 0$ is the power form $D = a (x+b)^(p') + d$ ($p' = -p in (0, 1)$),
which tends to the pure power $u^(p')$ as $k -> infinity$. $p = -1$ is the straight line $phi = u$ for any $k$.

#figure(
  table(
    columns: 4,
    align: (center, left, left, left),
    ..hd[$p$][name][$phi(u)$][original form of $D(x)$],
    [$p > 0$], [inverse power (Bessel horn)], [@eq-phip], [$a\/(x+b)^p + c$],
    [$1$], [hyperbola], [$(1+k) u\/(1 + k u)$], [$a\/(x+b) + c$],
    [$-> 0$], [log form], [$ln(1 + k u)\/ln(1+k)$], [$c - a ln(x+b)$],
    [$-> infinity$], [exponential form], [$(1 - e^(-kappa u))\/(1 - e^(-kappa))$], [$c + a e^(-beta x)$],
    [$-1 < p < 0$], [power form], [$((1+k u)^(-p) - 1)\/((1+k)^(-p) - 1)$], [$a (x+b)^(p') + d$],
    [$-1$], [straight line], [$u$], [$a x + c$],
  ),
  caption: [Main members of $phi_p$ obtained from the inverse-power form.],
) <tab-limits>

#figure(
  image("fig_en/types.png", width: 100%),
  caption: [Types of $phi_p$. (a) $p$ varied at $k$ = 10: from the straight line ($p = -1$) through the power form, the log form and the hyperbola, the larger $p$, the steeper the rise at the entry.
    (b) Increasing $p$ with $p k = kappa$ = 3 fixed approaches the exponential form (dashed).
    (c) The whole hyperbola $p = 1$ (dotted) and its part on $[0, 1]$ (solid). Dashed lines are the asymptotes and the dot is the center, which lies on the anti-diagonal (black dotted line).],
) <fig-types>

As concrete example values, for a horn bell one can choose $p$ = 1.587 and $k$ = 18.16 on an interval going from the rim at $D_0$ = 300 mm to $D_1$ = 12 mm at $L$ = 1450 mm
(if needed, a linear term and a local perturbation are added for adjustment, as in $D = D_0 + (D_1 - D_0 - q L) phi_p (u) + q L u + delta D(x)$).
For a horn mouthpipe, one can choose the log form with $s$ = 1.75 on an interval widening from $D_0$ = 7.5 mm at the mouthpiece exit to $D_1$ = 12 mm at $L$ = 450 mm.
The numerical examples below and the computations of @sec-imp use these two as the base.

= A measure of the bulge: the slope decay $Lambda$ <sec-lambda>

== The slope decay rate $lambda$

$phi(u) - u$ is the deviation from the straight taper (the bulge), positive for a concave shape. Its maximum and where it occurs,

$ h = max_(0 <= u <= 1) (phi(u) - u), quad u_h = op("arg max")_(0 <= u <= 1) (phi(u) - u) $ <eq-h>

are called the *bulge size* $h$ and the *bulge position* $u_h$. In diameter, the difference from the straight taper at $x_h = L u_h$, where it is largest, is $(D_1 - D_0) thin h$ [mm].
$h$ is easy to see in a plot, but it is found only by differentiating $phi$ and searching for the maximum, and its relation to the functional form is involved. We therefore build another measure that is easier to handle in formulas.

For a concave $phi$, the slope $phi'$ decreases from the entry to the exit,
and this decrease produces the bulge. Measuring the decrease by $phi''$ itself drags in the size of the slope $phi'$ (where the slope is large, $phi''$ is large even for the same fractional decrease).
We therefore measure the decrease relative to the slope and call it the *slope decay rate*:

$ lambda(u) = - (phi''(u))/(phi'(u)) = - dif/(dif u) ln phi'(u) $ <eq-lamloc>

$lambda$ is the fraction by which the slope decreases per unit length; if $lambda$ is constant, $phi' prop e^(-lambda u)$ decays exponentially.
This is the same view as the attenuation constant $alpha$ when an amplitude decay is written $e^(-alpha x)$ in physics.
$lambda >= 0$ everywhere is equivalent to concavity.

*Name in mathematics.* $f''\/f' = (ln f')'$ is called the *pre-Schwarzian derivative* or the *nonlinearity* in analysis. It

- is unchanged when $f$ is replaced by $c_1 f + c_0$ (vertical scaling and shift), and only multiplied by a constant under horizontal scaling,
- is zero if and only if $f$ is linear (a straight line).

So it measures only how far a function departs from a straight line, which suits it as the basis of a bulge measure.
In this document we call it the "slope decay rate" to make its meaning for a bore profile clear.

*Difference from geometric curvature.* $lambda$ is not the curvature in the geometric sense. The curvature of a graph $y = f(x)$ is

$ kappa_"geo" = (f'')/(1 + f'^2)^(3\/2) $

the rate at which the tangent direction turns per unit arc length. It changes with the ratio of the scales of the axes, so mouthpipes and bells, whose ratios of diameter (a few mm to a few hundred mm) to length (a few hundred mm) differ greatly,
cannot be compared on the same scale. The two are related by
$kappa_"geo" = -lambda thin phi' \/ (1 + phi'^2)^(3\/2)$: the same $phi''$ is divided either by the slope or by $(1 + phi'^2)^(3\/2)$.

== The slope decay $Lambda$

The integral of $lambda$ over the interval (also its mean, since the interval has length 1) is called the *slope decay*:

$ Lambda = integral_0^1 lambda(u) dif u = ln (phi'(0))/(phi'(1)) = ln (D'(0))/(D'(L)) $ <eq-lambda>

Being the natural log of the ratio of the end slopes, its unit, if any, is the Np (neper)#footnote[The neper (symbol Np) is a dimensionless unit expressing the ratio of two quantities as a natural logarithm, named after J. Napier, who devised logarithms. It is used in acoustics and in the theory of transmission lines in telecommunications as the unit (Np/m) of the attenuation constant $alpha$ when an amplitude decay is written $e^(-alpha x)$. For amplitude ratios, 1 Np $= 20 \/ ln 10$ dB $approx 8.686$ dB. Here it is borrowed to indicate "the natural log of a ratio of slopes".]. $Lambda$ has the following properties, which make it usable as a measure of the bulge.

1. *It depends only on the end slopes.* It does not change when $D$ is scaled or $x$ is stretched, so it applies on the same scale to mouthpipes and bells.
2. *Its sign is the direction of the bulge.* Zero for a straight line, positive when concave, negative when convex. Flipping about the midpoint of the line ($1 - phi(1-u)$) gives $Lambda -> -Lambda$.
3. *It is proportional to the bulge size $h$ (@eq-h).* As shown in @sec-small, $h approx Lambda\/8$ for small $Lambda$ for every $p$.
   For example, a mouthpipe widening from $D_0$ = 7.5 mm to $D_1$ = 12 mm with $Lambda$ = 1 is at most about $4.5 times 1\/8 approx 0.56$ mm wider than the straight taper.
4. *It is exactly the shape parameter of the log and exponential forms.* For the log form @eq-log, $phi'(0)\/phi'(1) = 1 + k$, so $Lambda = ln(1+k) = s$. For the exponential form @eq-exp, $Lambda = kappa$.

== Building $phi$ from $lambda$

Integrating @eq-lamloc gives $phi' = C exp(-integral_0^u lambda)$, and $phi(1) = 1$ fixes $C$:

$ phi(u) = (integral_0^u e^(-Lambda_c (t)) dif t)/(integral_0^1 e^(-Lambda_c (t)) dif t), quad Lambda_c (u) = integral_0^u lambda(t) dif t $ <eq-recon>

So monotone functions $phi$ and functions $lambda(u)$ correspond one to one. *Choosing a functional form means choosing how to distribute the slope decay rate $lambda$ over the interval*;
$Lambda$ is the total and the shape of $lambda\/Lambda$ is the distribution. At the same $Lambda$, the decay can be concentrated at the entry, spread evenly, or concentrated at the exit (@fig-phi).

= Describing $phi_p$ by $(Lambda, p)$ <sec-family>

== $lambda$ and $Lambda$

From @eq-phip, $phi_p' prop (1 + k u)^(-(p+1))$, so

$ lambda(u) = ((p+1) k)/(1 + k u), quad Lambda = (p+1) ln(1+k), quad k = e^(Lambda\/(p+1)) - 1 $ <eq-lamk>

and *given $Lambda$, $k$ follows in closed form*. We therefore describe a shape by $(Lambda, p)$.

- For $p > -1$, $lambda$ is large at the entry ($u = 0$) and decreases toward the exit. The larger $p$, the more even it is, and for $p -> infinity$ (exponential form) it is constant, $lambda = Lambda$.
  With $Lambda$ fixed and $p -> infinity$, $k approx Lambda\/(p+1) -> 0$ and $p k -> Lambda = kappa$, in agreement with @eq-exp.
- $p < -1$ can also be used in @eq-phip as it stands; for $Lambda > 0$, $-1 < k < 0$ and $lambda$ increases toward the exit (the decay is concentrated at the exit).
  $p = -2$ is the quadratic $phi = ((1 + k u)^2 - 1)\/((1+k)^2 - 1)$ (constant $phi''$), and $p -> -infinity$ is again the exponential form.
- As $p -> -1$ with $Lambda$ fixed, the decay gathers at one end point and the shape approaches a straight line (with a corner at the end).

== The family with constant $-phi''\/phi'^m$

For the log form $-phi''\/phi'^2$ is constant, and for the exponential form $-phi''\/phi'$ is constant. In general, solving

$ -phi'' = c thin phi'^m quad (c "constant") $ <eq-ode>

with $g = phi'$ makes $g^(1-m)$ linear in $u$, so $phi'$ has the form $(1 + k u)^(-(p+1))$, which is exactly $phi_p$ of @eq-phip, with the exponents related by

$ m = (p+2)/(p+1) $

$m = 2$ is the log form, $m = 3\/2$ the hyperbola, $m = 1$ the exponential form and $m = 0$ the quadratic. The family derived from the inverse-power form coincides with the full set of solutions of this differential equation.
The ratio of the second derivatives at the ends is $phi''(0)\/phi''(1) = e^(m Lambda)$, which, at equal $Lambda$, depends only on $m$.

#figure(
  image("fig_en/phi_lambda.png", width: 100%),
  caption: [$phi_p$ at equal $Lambda$. Left: the mouthpipe value $Lambda$ = 1.75; right: the bell value $Lambda$ = 7.64. Top: shape (left: deviation from the straight line $phi - u$); bottom: $lambda(u)$.
    For $p > -1$ the decay is concentrated toward the entry ($u = 0$), more evenly the larger $p$, constant for the exponential form, and toward the exit for $p < -1$ (quadratic, $p = -4$).],
) <fig-phi>

= Symmetries: flip and duality <sec-sym>

== Flip

Flip the graph point-symmetrically about the midpoint $(1\/2, 1\/2)$ of the line $phi = u$. A point $(u, phi)$ goes to $(1 - u, 1 - phi)$, so the flipped function is

$ phi^*(u) = 1 - phi(1 - u) $

which satisfies $phi^*(0) = 0$ and $phi^*(1) = 1$. Since $phi^*' (u) = phi'(1-u)$ and $phi^*'' (u) = -phi''(1-u)$, the slope decay rate becomes

$ lambda^*(u) = -(phi^*'' (u))/(phi^*' (u)) = (phi''(1-u))/(phi'(1-u)) = -lambda(1 - u) $

reversed left to right with its sign changed. Integrating, $Lambda^* = -Lambda$: concave and convex are exchanged.

Applied to $phi_p$, with $A = 1 - (1+k)^(-p)$,

$ 1 - phi_p (1 - u; k) = (A - 1 + (1 + k - k u)^(-p))/A = ((1 + k - k u)^(-p) - (1+k)^(-p))/A $

The numerator factors by $(1+k)^(-p)$, since $1 + k - k u = (1+k)(1 + k' u)$ with $k' = -k\/(1+k)$:

$ (1 + k - k u)^(-p) - (1+k)^(-p) = (1+k)^(-p) ((1 + k' u)^(-p) - 1) $

For the denominator, $1 + k' = 1\/(1+k)$ gives $(1+k)^p A = (1+k)^p - 1 = (1 + k')^(-p) - 1$. Together,

$ 1 - phi_p (1 - u; k) = ((1 + k' u)^(-p) - 1)/((1 + k')^(-p) - 1) = (1 - (1 + k' u)^(-p))/(1 - (1 + k')^(-p)) = phi_p (u; k'), quad k' = -k/(1+k) $ <eq-flip>

so flipping returns a $phi_p$ with the same $p$ (the family is closed under the flip). For $k > 0$, $-1 < k' < 0$, and
$Lambda' = (p+1) ln(1 + k') = -(p+1) ln(1+k) = -Lambda$, consistent with the general result above.
For the log form ($p -> 0$), $s = ln(1+k) -> -s$; for the exponential form, $kappa -> -kappa$.

== Duality (reflection across the anti-diagonal)

*Definition.* Reflect the graph across the anti-diagonal $u + phi = 1$. This reflection maps a point $(u, phi)$ to $(1 - phi, thin 1 - u)$.
A point $(t, phi(t))$ of the original graph goes to $(1 - phi(t), thin 1 - t)$, so the reflected function $psi$ satisfies $psi(1 - phi(t)) = 1 - t$.
With $u = 1 - phi(t)$, $t = phi^(-1)(1 - u)$, so

$ psi(u) = cal(R)[phi](u) = 1 - phi^(-1)(1 - u) $ <eq-dual>

$psi(0) = 1 - phi^(-1)(1) = 0$ and $psi(1) = 1 - phi^(-1)(0) = 1$, so $psi$ is again an increasing normalized function.
Reflecting twice gives back the original ($cal(R)[cal(R)[phi]] = phi$).

*Derivatives.* Let $t = phi^(-1)(1 - u)$. Differentiating $phi(t) = 1 - u$ in $u$ gives $phi'(t) thin dif t\/dif u = -1$, i.e. $dif t\/dif u = -1\/phi'(t)$. Hence

$ psi'(u) = - (dif t)/(dif u) = 1/(phi'(t)), quad
  psi''(u) = dif/(dif u) 1/(phi'(t)) = - (phi''(t))/(phi'(t)^2) (dif t)/(dif u) = (phi''(t))/(phi'(t)^3) $

Since $phi' > 0$, $psi''$ has the same sign as $phi''$: *concave maps to concave* (unlike the flip).

*Exchange of $lambda$ and $mu$.* Let $mu = -phi''\/phi'^2$. From the above,

$ lambda_psi (u) = - (psi'')/(psi') = - (phi''(t))/(phi'(t)^2) = mu_phi (t), quad
  mu_psi (u) = - (psi'')/(psi'^2) = - (phi''(t))/(phi'(t)) = lambda_phi (t) $ <eq-dualswap>

so *the duality exchanges the slope decay rate $lambda$ and $mu$* (positions correspond by $u <-> t = phi^(-1)(1-u)$).

*$Lambda$ is unchanged.* The end slopes are $psi'(0) = 1\/phi'(1)$ and $psi'(1) = 1\/phi'(0)$, so

$ Lambda_psi = ln (psi'(0))/(psi'(1)) = ln (phi'(0))/(phi'(1)) = Lambda_phi $

As a check by integration, with $u = 1 - phi(t)$ and $dif u = -phi'(t) dif t$ ($t: 1 -> 0$ as $u: 0 -> 1$),
$Lambda_psi = integral_0^1 mu_phi (t) phi'(t) dif t = integral_0^1 (-phi''\/phi') dif t = Lambda_phi$, the same result.

*Where $phi_p$ goes.* If $phi$ satisfies @eq-ode, $-phi'' = c thin phi'^m$, then

$ -psi'' = -(phi'')/(phi'^3) = c thin phi'^(m-3) = c thin psi'^(3-m) $

(using $psi' = 1\/phi'$), so $psi$ satisfies the same type of equation with exponent $3 - m$. Solving for the $p'$ that maps $m = (p+2)\/(p+1)$ to $3 - m$,

$ (p' + 2)/(p' + 1) = 3 - (p+2)/(p+1) = (2p + 1)/(p + 1)
  quad <==> quad 1 + 1/(p'+1) = 2 - 1/(p+1)
  quad <==> quad 1/(p' + 1) = p/(p + 1)
  quad <==> quad p' = 1/p $

Once $m$ is fixed, the normalized solutions have a single parameter ($k$), which is fixed by $Lambda$ (@eq-lamk). Since $Lambda$ is kept,

$ cal(R)[phi_p (dot; Lambda)] = phi_(1\/p) (dot; Lambda) $ <eq-dualp>

$p = 0$ (log form, $m = 2$) maps to $p = infinity$ (exponential form, $m = 1$), and $p = 1$ (hyperbola, $m = 3\/2$) maps to itself.
The hyperbola is self-dual because, as seen in @sec-derive, the center of the rectangular hyperbola lies on the anti-diagonal and the curve is symmetric about it.

*Bulge.* The distance from a point of the graph to the line $phi = u$ is $(phi - u)\/sqrt(2)$. The line $phi = u$ crosses the anti-diagonal at right angles,
so it is mapped to itself by the reflection and distances to it are preserved. Hence the bulge size is preserved ($h_psi = h_phi$),
and the point of maximum $(u_h, phi(u_h)) = (u_h, u_h + h)$ goes to $(1 - u_h - h, thin 1 - u_h)$, so the bulge position becomes

$ u_h^psi = 1 - u_h - h $

For example, the log form with $Lambda$ = 1.75 has $u_h$ = 0.361 and $h$ = 0.210, so its dual, the exponential form, has $u_h$ = 1 − 0.361 − 0.210 = 0.429 (in agreement with @tab-shape).
*A dual pair has the same $Lambda$ and the same bulge size $h$; only the bulge position $u_h$ differs.*

#figure(
  table(
    columns: 4,
    ..hd[$p$][$1\/p$][pair][property],
    [$0$ (log)], [$infinity$ (exp)], [log ↔ exponential], [$mu$ constant ↔ $lambda$ constant],
    [$-1\/2$], [$-2$ (quadratic)], [concentrated at entry ↔ at exit], [$m = 3$ ↔ $m = 0$],
    [$1$ (hyperbola)], [$1$], [self-dual], [$m = 3\/2$],
    [$2$], [$1\/2$], [], [$m = 4\/3$ ↔ $m = 5\/3$],
  ),
  caption: [Dual pairs. Checking @eq-dualp numerically, the two sides differ by about $10^(-10)$.],
)

#figure(
  image("fig_en/dual.png", width: 100%),
  caption: [Dual pairs ($Lambda$ = 3). Solid and dashed lines of the same pair. The dotted line on the left is the anti-diagonal. $lambda$ and $mu$ are exchanged between the middle and right panels.],
) <fig-dual>

The flip followed by the duality is the inverse function (exchange of $u$ and $phi$), which maps $(Lambda, p) -> (-Lambda, 1\/p)$.

= Expansion for small $Lambda$ <sec-small>

== Expansion of $lambda$ and $phi$

We look at how the slope decay rate $lambda(u)$ behaves when $Lambda$ is small. Fix $p$ and let $a = p + 1$; @eq-lamk reads

$ lambda(u) = (a k)/(1 + k u), quad k = e^(Lambda\/a) - 1 $

Since $k -> 0$ as $Lambda -> 0$, we expand each in powers of $Lambda$. First, from $e^z = 1 + z + z^2\/2 + O(z^3)$,

$ k = Lambda/a + Lambda^2/(2a^2) + O(Lambda^3), quad
  a k = Lambda + Lambda^2/(2a) + O(Lambda^3) $

Next, since $k u$ is small, $1\/(1 + k u) = 1 - k u + O(k^2)$ with $k u = Lambda u\/a + O(Lambda^2)$, so

$ 1/(1 + k u) = 1 - (Lambda u)/a + O(Lambda^2) $

Multiplying the two and keeping terms up to $Lambda^2$,

$ lambda(u) = (Lambda + Lambda^2/(2a)) (1 - (Lambda u)/a) + O(Lambda^3)
  = Lambda + Lambda^2/(2a) - (Lambda^2 u)/a + O(Lambda^3) $

that is,

$ lambda(u) = Lambda + Lambda^2/(p+1) (1/2 - u) + O(Lambda^3) $ <eq-lamexp>

Since $integral_0^1 (1\/2 - u) dif u = 0$, integrating the right side indeed gives back $Lambda$ (the second-order term does not change the mean, only the distribution).
For the exponential form ($p -> infinity$) the second-order term vanishes, consistent with $lambda = Lambda$ holding exactly.

From this, *to first order $lambda = Lambda$ (constant) for every $p$*, and $p$ first appears at second order as the "tilt" $1\/(p+1)$.
For $p > -1$, $lambda$ is above its mean on the entry side ($u < 1\/2$); for $p < -1$, on the exit side. Substituting into @eq-recon gives

$ phi_p (u) = u + Lambda/2 u(1-u) + (dots.c)_(p"-independent") + Lambda^2/(12(p+1)) u(1-u)(1-2u) + O(Lambda^3) $ <eq-expand>

1. *Bulge.* $h = max(phi - u)$ occurs near $u = 1\/2$ and $h = Lambda\/8 + O(Lambda^3)$. Let $e(Lambda)$ be the signed largest deviation from the straight line; the flip (@sec-sym) changes the sign of $Lambda$ without changing $p$, so $e(-Lambda) = -e(Lambda)$ and there are no even-order terms ($e = h$ for $Lambda > 0$).
   For a mouthpipe, $h_"mm" approx (D_1 - D_0) Lambda \/ 8$: the log form of @sec-imp with $Lambda$ = 0.5 is predicted at 0.281 mm and actually has 0.280 mm.
2. *The effect of $p$ on the shape* has the form $u(1-u)(1-2u)$ (moving the bulge toward the entry or the exit), and the largest difference from the exponential form is
   $ max abs(phi_p - phi_infinity) approx sqrt(3) / 216 thin Lambda^2 / abs(p+1) $ <eq-c2>
   Compared with numerical values at $Lambda$ = 0.01, the ratio is 1.001–1.007 depending on $p$: the approximation is good.
3. *Mouthpipe versus bell.* For a mouthpipe, $Lambda tilde 1.75$, and the log and exponential forms differ by about 0.025 in $phi$, about 0.1 mm in diameter.
   For a bell, $Lambda approx 7.6$, and the difference, proportional to $Lambda^2$, is about 20 times larger, over 0.3 in $phi$ (@fig-scaling).
   This matters when a bore profile is specified by numbers. A design often fixes the end diameters $D_0$ and $D_1$ plus the diameter at one intermediate point
   (for example, 150 mm from the entry). Since $phi_p$ has two shape parameters $(Lambda, p)$, one intermediate point leaves one of them ($p$) undetermined.
   For a mouthpipe, once $Lambda$ is matched to pass through the intermediate point, the shape is nearly the same whatever $p$ is (the effect of $p$ stays a small difference of order $Lambda^2$),
   so in practice $p$ need not be fixed. For a bell, $p$ changes the shape greatly, so another condition, such as the rim angle, is needed to fix $p$ as well.

#figure(
  image("fig_en/scaling.png", width: 100%),
  caption: [Left: largest difference from the exponential form (solid) and the second-order approximation @eq-c2 (dashed). They agree well for $Lambda lt.tilde 1$ and scale as $Lambda^2$.
    Right: bulge $h$. For $Lambda lt.tilde 1$ all $p$ follow $Lambda\/8$; for large $Lambda$ they separate by $p$. $p = -1\/2$ and the quadratic, and log and exponential, are dual pairs with the same $h$.],
) <fig-scaling>

== Shape features at equal $Lambda$ <sec-table>

#figure(
  table(
    columns: 10,
    align: (center, left) + (right,) * 8,
    ..hd[$Lambda$][name][$p$][$m$][$k$][$phi'(0)$][$phi'(1)$][$h$][$Lambda\/8$][$u_h$],
    ..tj.shape.flatten().map(en),
  ),
  caption: [Features of $phi_p$ at equal $Lambda$. $h, u_h$ are the maximum of $phi - u$ and its position.
    At $Lambda$ = 1.75, $h$ is close to $Lambda\/8$ = 0.219 and the effect of $p$ shows in the bulge position $u_h$. Dual pairs (log and exponential, $p = -0.5$ and quadratic) have the same $h$ and different $u_h$.],
) <tab-shape>

= Input impedance <sec-imp>

== Conditions of the computation

In the bore profile of a virtual horn, only $phi$ of the mouthpipe or of the bell is changed, the input impedance is computed, and the peak heights and pitches of the Bb horn are compared.
The bore profile is represented as a chain of short conical segments (about 2 mm long), the input impedance of the joined pipe is computed, and the frequencies and heights of its peaks are read off.
Viscous and thermal losses at the wall (the formulas of Fletcher and Rossing) and radiation from the open end at the rim (the radiation impedance of an unflanged pipe) are included.

- The horn consists of a mouthpiece (64 mm long; cup diameter 17.6 mm, throat 4.5 mm, exit 6.5 mm), a mouthpipe, tubing mostly of ⌀12 (slides and valve section) and a bell. The Bb horn is 2756.0 mm long, and the total length is not changed (the pitch is not retuned).
- The effect of the player's right hand in the bell is approximated by correcting the bore profile within 220 mm of the rim (right-hand correction). Frequencies 0–1500 Hz, air at 24 °C.
- The mouthpipe is $D = 7.5 + 4.5 thin phi(u)$, $u$ = length from the mouthpiece exit / 450, and ⌀12 beyond.
- The bell has the form of the example in @sec-derive, $D = D_0 + (D_1 - D_0 - q L) phi_p (u) + q L u$; the linear term $q L u$ is kept and the local perturbation $delta D$ is left out.
  The rim diameter 300 and the position 1450 where it reaches ⌀12 are not changed.

The *base virtual horn*, following the numerical examples of @sec-derive, has a log-form mouthpipe with $Lambda$ = 1.75 and a bell with $p$ = 1.587, $k$ = 18.16 ($Lambda$ = 7.639).
Its Bb horn f' (6th partial; Helmholtz pitch names) is at #num(tj.base.ref_cents, 1) cents and #num(tj.base.ref_dB, 2) dB. Cents are deviations from the nearest note of equal temperament with a' = 442 Hz.
When mouthpipes are compared the bell is kept at the base, and when bells are compared the mouthpipe is kept at the base.
Mouthpipes are compared against the straight taper without bulge ($Lambda = 0$) as the reference; bells are compared against the base bell.

The figures first show the peak heights and pitches themselves, then their differences from the reference. The pitch difference is the difference of (cents of each partial − cents of f'),
which corresponds to the difference in the partial series after retuning the total length to bring f' back.
In the tables, "f'" is the cents of f' (deviation from equal temperament) and its difference from the reference; "low" and "mid" are the mean dB differences of partials 2–4 and 8–10. In the text, partials 8–10 are called the "middle partials".

== Mouthpipe

#figure(
  table(
    columns: 10,
    align: (center, left) + (right,) * 8,
    ..hd[group][form][$p$][$Lambda$][$h$ [mm]][$x_h$ [mm]][f' [cents]][Δf' [cents]][low [dB]][mid [dB]],
    ..tj.mp.flatten().map(en),
  ),
  caption: [Bb horn values for different mouthpipe $phi$ (differences from the straight taper; the bell is the base bell throughout). Group a: log form with $Lambda$ varied; b: $p$ varied at equal $Lambda$;
    c: $p$ varied with the bulge $h$ fixed at 0.945 mm, that of the log form with $Lambda$ = 1.75.],
) <tab-mp>

#figure(image("fig_en/mp_D.png", width: 100%), caption: [Mouthpipe bore profiles $D(x)$. Black is the reference straight taper. Shown on 0–450 mm (⌀12 beyond).]) <fig-mpD>
#figure(image("fig_en/mp_shape.png", width: 100%), caption: [Difference of the mouthpipe from the straight taper. Dots mark $(x_h, h)$.]) <fig-mpshape>
#figure(image("fig_en/mp_abs.png", width: 100%), caption: [Bb horn peak heights (top) and deviations from equal temperament (bottom). Black is the reference straight taper.]) <fig-mpabs>
#figure(image("fig_en/mp_diff.png", width: 100%), caption: [Differences of @fig-mpabs from the straight taper. Top: peak height; bottom: partial series (difference in cents relative to f').]) <fig-mpdiff>

*Findings*

1. *Bulging away from the straight taper lowers the low partials and raises the middle ones* (group a). The crossover is at partials 5–6 (about 300–350 Hz).
   Bulging the log form from $Lambda$ = 0 to 3 changes partials 2–4 by −2.8 dB on average and partials 8–10 by +2.1 dB. Above partial 13 almost nothing moves (within 0.3 dB).
   Per unit $Lambda$, the low partials drop by about 1 dB (saturating at large $Lambda$) and the middle ones rise by about 0.7 dB.
2. *Pitch.* f' rises by about 6.5 cents per unit $Lambda$. Relative to f', the lower the partial the more it drops (the 2nd partial by −45 cents at $Lambda$ = 3),
   and partials above the 8th drop uniformly by 15–25 cents at $Lambda$ = 3.
3. *Even at equal $Lambda$, $p$ makes a difference of about 0.6 dB* (group b). At $Lambda$ = 1.75 the hyperbola is nearly the same as the log form (within 0.1 dB);
   the exponential form raises the middle partials 0.3 dB less, and the quadratic lowers the low partials 0.4 dB less and raises the middle partials 0.6 dB less. At $Lambda$ = 3 the differences grow.
4. *Even at equal $h$, differences remain, ordered by the bulge position $x_h$* (group c). The rise of partials 8–10 is
   +1.35 dB at $x_h$ = 130 ($p = -0.5$), +1.14 at 162 (log), +1.01 at 178 (hyperbola), +0.86 at 193 (exponential) and +0.60 at 225 (quadratic): about −0.008 dB/mm.
   The rise of f' follows the same order, +12.2 → +8.7 cents. The closer the bulge is to the entry, the larger the effect.
5. Dual pairs (log and exponential, $p = -0.5$ and quadratic) have the same $Lambda$ and $h$ and differ only in $x_h$, and that difference shows up directly as an acoustic difference.
   A mouthpipe shape is therefore best judged by two quantities: the bulge size $Lambda$ and $p$, which sets its position.

== Bell

#figure(
  table(
    columns: 11,
    align: (center, left) + (right,) * 9,
    ..hd[group][form][$p$][$Lambda$][$k$][rim [°]][$Lambda_D$][f' [cents]][Δf' [cents]][low [dB]][mid [dB]],
    ..tj.bell.flatten().map(en),
  ),
  caption: [Bb horn values for different bell $phi_p$. The mouthpipe is the base log form with $Lambda$ = 1.75 throughout. Differences are from the base bell ($p$ = 1.587, $Lambda$ = 7.639).
    Group d: $p$ varied at equal $Lambda$.
    $Lambda_D = ln(D'(0)\/D'(L))$ is the value for the diameter itself, including the linear term. "rim" is the opening angle at the rim.],
) <tab-bell>

#figure(image("fig_en/bell_shape.png", width: 100%), caption: [Bell diameters. Left: 400 mm from the rim; right: whole bell (log axis). Black is the base bell ($p$ = 1.587, $Lambda$ = 7.639). All have $Lambda$ = 7.639 and differ only in $p$.]) <fig-bellshape>
#figure(image("fig_en/bell_abs.png", width: 75%), caption: [Bb horn peak heights (top) and deviations from equal temperament (bottom) for different bells. Black is the base bell ($p$ = 1.587, $Lambda$ = 7.639). The mouthpipe is the base log form with $Lambda$ = 1.75.]) <fig-bellabs>
#figure(image("fig_en/bell_diff.png", width: 75%), caption: [Differences of @fig-bellabs from the base bell ($p$ = 1.587, $Lambda$ = 7.639). Bottom: difference in cents relative to f'.]) <fig-belldiff>

*Findings*

1. *For a bell, shapes differ greatly even at equal $Lambda$.* At $Lambda$ = 7.64, changing $p$ from 0.5 to $infinity$ moves the rim opening angle from 83.4° to 36.9°,
   and Bb f' moves from the base by −55 cents ($p$ = 0.5) to +56 cents ($p$ = 4). The larger $p$ (the less open the rim), the lower the partials above the 8th; for the exponential form (rim 36.9°) partials 8–10 drop by 5.1 dB.
   As in @sec-small, at $Lambda approx 7.6$ it is $p$ that fixes the main part of the shape.
2. With the end diameters and the length fixed, the bell shape is fixed by the two numbers $(Lambda, p)$, so two design conditions (the rim angle and one intermediate diameter, for example) fix $(Lambda, p)$
   (in the range studied here, the rim angle changes monotonically with $p$ at fixed $Lambda$).
   For a bell one cannot say "same $Lambda$, similar sound"; one has to think in terms of the pair $(Lambda, p)$, or of the rim angle and the shape of the throat (the narrow side of the bell, roughly 200–700 mm from the rim).

= Relation to the Webster equation <sec-webster>

So far, $phi$, $lambda$ and $Lambda$ have been defined from the shape alone. Here we connect them to the wave equation in the pipe
and examine whether the results of @sec-imp can be explained qualitatively.

== The horn function

The sound pressure $P(x)$ (angular frequency $omega$, wavenumber $k = omega\/c$) in a pipe whose cross-section $S(x)$ varies slowly obeys Webster's horn equation

$ 1/S dif/(dif x) (S (dif P)/(dif x)) + k^2 P = 0 $ <eq-webster>

For a circular cross-section $S prop D^2$, so let $P = psi\/D$. From $P' = psi'\/D - psi D'\/D^2$, $S P' prop D psi' - psi D'$;
differentiating, $(S P')' prop D psi'' + D' psi' - D' psi' - psi D'' = D psi'' - psi D''$, and dividing by $S prop D^2$ gives

$ psi'' + (k^2 - U(x)) psi = 0, quad U(x) = (D''(x))/(D(x)) $ <eq-schr>

$U$ is called the *horn function* (Webster potential) and plays the same role as the potential in the Schrödinger equation of quantum mechanics.
Where $k^2 > U$ waves propagate; where $k^2 < U$ they cannot (they are evanescent), and reflection occurs. $U$ converted to a frequency,
$f_U = c sqrt(abs(U)) \/ (2 pi)$, serves as a "local cutoff frequency" at that position.

== Horn function and slope decay rate

From $D = D_0 + (D_1 - D_0) phi(u)$ in @eq-phip, $D' = (D_1 - D_0) phi'\/L$ and $D'' = (D_1 - D_0) phi''\/L^2$; using $phi'' = -lambda phi'$, $D'' = -(lambda\/L) D'$. Therefore

$ U(x) = - lambda(u)/L dot (D'(x))/(D(x)) $ <eq-webU>

*The horn function is the product of the slope decay rate $lambda\/L$ and the relative flare rate $D'\/D$.* It follows that:

1. *$U = 0$ for the straight taper (a cone).* The cone is the shape in which spherical waves propagate unchanged; in the Webster equation $U = 0$ only for a cone (or a cylinder).
   Together with $lambda = 0$ being equivalent to a straight line, $lambda$ carries the "deviation from a cone" directly into the acoustic potential.
   This is acoustic support for choosing the slope decay $Lambda$ as the bulge measure.
2. *Sign.* For a concave shape ($lambda > 0$) widening like a mouthpipe ($D' > 0$), $U < 0$ (a well); narrowing like a bell (seen from the rim, $D' < 0$), $U > 0$ (a barrier).
3. *For small $Lambda$, $U$ is proportional to $Lambda$ and independent of $p$.* From $lambda approx Lambda$ in @eq-lamexp, $U approx -(Lambda\/L) D'\/D$;
   $p$ enters $U$ only at order $Lambda^2$. This agrees with $Lambda$ being the main control for the mouthpipe and $p$ having a small effect (@sec-imp).
4. *Relation to exactly solvable shapes.* For a pure exponential horn $D = A e^(-beta x)$, $lambda\/L = beta$ and $D'\/D = -beta$, so $U = beta^2$ (constant: the cutoff of the exponential horn).
   For a pure Bessel horn $D = a (x+b)^(-p)$, $lambda\/L = (p+1)\/(x+b)$ and $D'\/D = -p\/(x+b)$, so $U = p(p+1)\/(x+b)^2$.
   Our $phi_p$ carries an offset in the limiting diameter $c$, so $U$ is not exactly of these forms, but near the rim, where $c$ is small compared with the diameter, it is close to a Bessel horn.

#figure(image("fig_en/webster.png", width: 100%),
  caption: [Horn function converted to frequency. (a)(b) Depth of the mouthpipe well $c sqrt(-U)\/(2 pi)$; (c) local cutoff of the bell $f_c = c sqrt(U)\/(2 pi)$.
    Dotted lines are the peak frequencies of the Bb horn of the base virtual horn (every other one from the 2nd partial).]) <fig-webster>

== Mouthpipe: depth of the well and the partials it affects

#figure(
  table(
    columns: 6,
    align: (center, left, right, right, right, right),
    ..hd[group][form][$Lambda$][entry [Hz]][exit [Hz]][$integral U dif x$ [$10^(-3)$/mm]],
    ..tj.webster.mp.flatten().map(en),
  ),
  caption: [Depth of the mouthpipe well $c sqrt(-U)\/(2 pi)$ at the entry ($x = 0$) and the exit ($x = 450$), and the integral of $U$.],
) <tab-webmp>

*What a deep well means acoustically.* @eq-schr can be rewritten as $psi'' + k^2 n(x)^2 psi = 0$ with

$ n(x)^2 = 1 - U(x)/k^2 = 1 + (f_U (x)/f)^2 quad (U < 0) $

$n$ plays the role of the refractive index in optics, and $k n$ is the effective local wavenumber. A well ($U < 0$) is a place with $n > 1$, "slow" for sound:
the phase advances more while crossing it, so the pipe looks acoustically longer. The deeper the well (the larger $f_U$), the stronger this effect.
Since $n^2 - 1 = (f_U\/f)^2$, *the same well acts more strongly the lower the frequency*, and hardly at all at high frequencies (dispersion).
For example, at the entry for $Lambda$ = 1.75 ($f_U$ = 340 Hz), $n^2 approx 9.4$ for the 2nd partial (117 Hz), 1.9 for f' (351 Hz) and 1.2 for the 13th partial (781 Hz).
The bulge makes the region near the entry a "longer" pipe for the low partials only. This view agrees with the low partials going flatter relative to f' the lower they are (@sec-imp; the 2nd partial by −45 cents at $Lambda$ = 3).
Near the entry, however, $n$ departs far from 1 and the wavenumber changes abruptly between inside and outside the well, so the premise of slow variation does not hold.

- The mouthpipe well is deep at the entry and shallow, 40–90 Hz, at the exit (@fig-webster (a)(b)). At the entry $D$ is small and $lambda$ is large ($p > -1$), so both factors of @eq-webU are large together.
  Increasing $Lambda$ deepens the entry well rapidly, from 87 Hz ($Lambda$ = 0.5) to 1044 Hz ($Lambda$ = 3).
- $U$ matters when $abs(U)$ is not negligible against $k^2$, that is, at frequencies not above about $f_U$. At $Lambda$ = 1.75 the entry value is 340 Hz,
  so at the 13th partial (781 Hz) $abs(U)\/k^2 lt.tilde (340\/781)^2 approx 0.19$ (at the entry) and $(50\/781)^2 approx 0.004$ over most of the pipe.
  This explains why the peaks above the 13th partial hardly move with the mouthpipe shape (@sec-imp).
- Changing $p$ at equal $Lambda$ changes the shape of the well greatly ($p = -0.5$ is deep and concentrated at the entry, the quadratic is shallow and flat).
  That $p$ affects both the low and the middle partials is presumably because the different well shapes weigh differently at each frequency.
- Limitation: in perturbation theory, a change $delta U$ of the potential shifts the eigenvalue $k_n^2$ by the mean of $delta U$ weighted by $psi_n^2$.
  A well ($delta U < 0$) tends to lower resonances, but in the computation bulging raises f'.
  Because the mouthpipe sits right after the mouthpiece (a closed end), the substitution $P = psi\/D$ makes the end condition itself contain $D'$,
  and the entry well is as deep as frequencies near f' and cannot be treated as a perturbation, the direction of the pitch change is not determined by $U$ alone.
  What $U$ tells us is only up to which frequency band the shape has an effect; the direction and size of the pitch change are well explained by the area perturbation of @sec-perturb below.

== Bell: barrier and turning points

#figure(
  table(
    columns: 8,
    align: (left, right, right, right, right, right, right, right),
    ..hd[form][$p$][$f_c$ at rim [Hz]][turning pt. 2nd [mm]][turning pt. 6th [mm]][turning pt. 10th [mm]][Δf' [cents]][mid [dB]],
    ..tj.webster.bell.flatten().map(en),
  ),
  caption: [Local cutoff of the bell ($Lambda$ = 7.639). The turning point is the distance from the rim at which $f_c(x)$ equals the frequency of that partial (farther from the rim, $f_c$ falls below it).
    Δf' and "mid" (dB of partials 8–10) are differences from the base bell of @sec-imp.],
) <tab-webbell>

In the bell, $U$ increases toward the rim and forms a barrier (@fig-webster (c)). A wave of frequency $f$, coming from the mouthpiece side, is reflected near the point where $f_c(x) = f$ (the turning point).
We look at this with the WKB approximation (Wentzel–Kramers–Brillouin). Writing @eq-schr as $psi'' + K(x)^2 psi = 0$ with $K^2 = k^2 - U$,
if $K$ changes little over a wavelength ($abs(K') << K^2$), the solution is approximated by a plane wave with local wavenumber $K(x)$:

$ psi(x) approx K(x)^(-1\/2) exp(plus.minus i integral^x K(x') dif x') $

On the side where $K^2 < 0$ it decays exponentially, so the wave is reflected at the point $K = 0$ (the turning point). Resonances occur at frequencies where the phase
$integral_0^(x_t) K dif x$ from the closed end (mouthpiece) to the turning point $x_t$ is about $(n + "const") pi$. In other words, *the length to the turning point is the effective length of the pipe at that frequency*.
Near the rim $U$ changes rapidly and the premise of the approximation breaks down, so what follows is a guide to the trends.

1. *Pitch.* Increasing $p$ at equal $Lambda$ lowers the barrier near the rim but spreads it deeper (toward the throat). The turning points therefore move away from the rim (toward the mouthpiece),
   the effective length becomes shorter and the pitch rises. The turning point of the 2nd partial moves inward, 452 mm for $p$ = 0.5, 570 mm for the base and 698 mm for $p$ = 4,
   and f' rises −55 → 0 → +56 cents. The pitch trend of @sec-imp is well explained by this movement of the turning points.
2. *Peak height.* Above the $f_c$ at the rim there is no turning point; most of the wave is radiated as it is and the resonance weakens.
   For the exponential form the $f_c$ at the rim is only 282 Hz, and above the 5th partial (294 Hz) there is no turning point. This is why its peaks drop sharply from partials 5–6 (−5.1 dB at partials 8–10).
   As the $f_c$ at the rim falls, $p$ = 2.5 (861 Hz), $p$ = 4 (596 Hz), exponential (282 Hz), the drop of partials 8–10 grows: −1.1, −2.6, −5.1 dB.
   Since f' of the exponential form (351 Hz) also exceeds its rim $f_c$ and has no turning point, its place in the pitch order (+28.3 cents, below $p$ = 4) does not follow the same argument as the others.
3. *Roles of $Lambda$ and $p$.* Near the rim, the bell's $U$ is large through $(lambda\/L) abs(D'\/D)$, and both factors change by orders of magnitude with $p$.
   At $Lambda approx 7.6$, as in @sec-small, $p$ changes the distribution of $lambda$ greatly, so the height and spread of the barrier, that is, the positions of the turning points, are fixed mostly by $p$.
   In bell design, reading the pair $(Lambda, p)$ as "the height of the barrier at the rim ($f_c(0)$)" and "the spread of the barrier (positions of the turning points)" makes the acoustic meaning easier to grasp.

== Mouthpipe pitch: area perturbation <sec-perturb>

In @sec-imp, bulging the mouthpipe raised f' and lowered the 2nd partial. Since $U$ of @sec-webster could not explain this direction,
here we treat the Webster equation @eq-webster with the cross-section $S$ as it is, and estimate how much a small change of the cross-section moves the resonance frequencies.

*Rayleigh quotient.* Multiplying @eq-webster by $S$ gives

$ (S P')' + k^2 S P = 0 . $ <eq-webster-s>

Multiplying both sides by $P$, integrating over the whole pipe $0 <= x <= ell$ and integrating the first term by parts,

$ integral_0^ell (S P')' P dif x = [S P' P]_0^ell - integral_0^ell S P'^2 dif x . $

The boundary term vanishes at both ends: at the closed end $x = 0$ (mouthpiece rim) $P' = 0$, and at the open end $x = ell$ $P approx 0$ (radiation neglected). Rearranging the rest,

$ k^2 = (integral S P'^2 dif x)/(integral S P^2 dif x) $ <eq-rayleigh>

(the Rayleigh quotient). The numerator is the squared particle velocity weighted by the cross-section, the denominator the squared pressure weighted in the same way.

*Perturbation.* When the cross-section is changed as $S -> S + delta S$, the standing wave also changes as $P -> P + delta P$ and the wavenumber as $k^2 -> k^2 + delta(k^2)$.
Writing the numerator of @eq-rayleigh as $N = integral S P'^2 dif x$ and the denominator as $M = integral S P^2 dif x$, the first-order changes are

$ delta N = integral delta S thin P'^2 dif x + 2 integral S P' delta P' dif x, quad delta M = integral delta S thin P^2 dif x + 2 integral S P thin delta P dif x , $

and $k^2 = N\/M$ gives $delta(k^2) = (delta N - k^2 delta M)\/M$. Collecting the terms with $delta P$ and integrating the $delta P'$ term by parts,

$ 2 integral S P' delta P' dif x - 2 k^2 integral S P thin delta P dif x = 2 [S P' delta P]_0^ell - 2 integral ((S P')' + k^2 S P) delta P dif x . $

The integral on the right is 0 by @eq-webster-s. The boundary term also vanishes: $P' = 0$ at $x = 0$, and at $x = ell$ the changed wave also satisfies $P + delta P approx 0$, so $delta P = 0$.
That is, *the change of the wave shape $delta P$ does not change $k^2$ to first order* (this is what it means that a resonance $k^2$ is a stationary value of the Rayleigh quotient). Only the terms that contain $delta S$ directly remain:

$ delta(k^2) = (integral delta S (P'^2 - k^2 P^2) dif x)/(integral S P^2 dif x) . $

With $delta(k^2) = 2 k thin delta k$, dividing both sides by $2 k^2$ gives

$ (delta k)/k = (integral delta S (P'^2 - k^2 P^2) dif x)/(2 k^2 integral S P^2 dif x) . $ <eq-perturb>

Since the frequency is proportional to $k$, the pitch change in cents is $(1200\/ln 2) thin delta k\/k$.

$P'^2$ measures the particle velocity (kinetic energy) and $k^2 P^2$ the pressure (potential energy). *Widening at a velocity antinode (pressure node) raises the resonance; widening at a pressure antinode lowers it.*
This is the well-known rule of bore perturbation in musical acoustics. Unlike the case of $U$, @eq-perturb contains the condition at the closed end as it is.

*How the estimate is made.* For the reference pipe (with the straight-taper mouthpipe), with the mouthpiece rim as the closed end, the Webster equation is integrated numerically at the frequency of each peak found in @sec-imp
to obtain $P(x)$ (losses are left out; radiation enters only through the frequency).
The difference of cross-section $delta S$ of the bulged mouthpipe is put into @eq-perturb to predict the pitch change of each partial.

#figure(image("fig_en/perturb.png", width: 100%),
  caption: [(a) Sensitivity of pitch to a relative change $delta S\/S$ of the cross-section, $S (P'^2 - k^2 P^2)\/(2 k^2 integral S P^2 dif x)$ (cents/mm); positive means widening raises the pitch. Gray: the mouthpipe; dashed: the bulge position of the log form with $Lambda$ = 1.75.
    (b) Pitch difference from the straight taper: solid, computation of @sec-imp; dashed, prediction of @eq-perturb. (c) Computation versus prediction for all mouthpipe cases and partials.]) <fig-perturb>

1. *The prediction agrees well with the computation.* For all cases with $Lambda <= 1.75$ and all partials the difference is within #num(tj.perturb.err_small, 1) cents, and within #num(tj.perturb.err_all, 1) cents up to $Lambda$ = 3 (correlation coefficient #num(tj.perturb.corr, 3)).
   For example, for the log form with $Lambda$ = 1.75, the 2nd partial is predicted at −15.4 and computed at −15.5 cents, and f' at +13.0 and +11.6 cents.
   For large $Lambda$ the prediction comes out somewhat large (a first-order estimate departs when $delta S$ is large).
2. *Why f' rises.* At the top of the bulge (about 226 mm from the mouthpiece rim) the sensitivities are −0.28 for the 2nd partial, +0.25 for the 4th, +0.51 for f', −0.12 for the 8th and −0.56 cents/mm for the 10th (@fig-perturb (a)).
   For the 2nd partial the whole mouthpipe lies on the pressure-antinode side near the closed end, so widening lowers it. For f' the middle of the mouthpipe comes near the first pressure node (velocity antinode), so widening there raises it.
   This is why bulging lowers the low partials and raises f'. Above the 8th partial the sign of the sensitivity changes several times within the mouthpipe, so the effects cancel and stay small.
3. *$Lambda$ and $p$.* As in @sec-small, the bulge $delta S$ is proportional to $Lambda$ to first order, so the pitch change is nearly proportional to $Lambda$ ("f' about +6.5 cents per unit $Lambda$" in @sec-imp).
   $p$ moves the bulge and changes where it sits on the sensitivity distribution, so the pitch differs even at equal $Lambda$ or equal $h$ (groups b and c of @sec-imp).
4. The refractive-index view of @sec-webster shows that lower frequencies are affected more strongly but does not fix the direction of the pitch change; the direction and size are fixed by this area perturbation.
   Changes of the peak heights (dB) involve losses and radiation and are not treated by this estimate.

The discussion here covers only one-dimensional waves in the pipe; radiation from the rim, the right hand and wall losses are not included.
The computations of @sec-imp include them, so the explanation here is only for understanding the trends.

= Summary <sec-summary>

#table(
  columns: 3,
  align: (left, left, left),
  ..hd[][mouthpipe ($Lambda tilde 1$–$3$)][bell ($Lambda tilde 7$–$8$)],
  [what fixes the shape], [$Lambda$ at first order; $p$ moves the bulge at order $Lambda^2$], [both $Lambda$ and $p$; $p$ changes the main part of the shape],
  [shape difference due to $p$], [about 0.1–0.3 mm at $Lambda$ = 1.75], [tens of degrees in rim angle],
  [acoustic effect (Bb horn)], [$Lambda$: per unit, f' about +6.5 cents, low partials about −1 dB, middle partials about +0.7 dB. $p$ (bulge position): about 0.6 dB in the middle partials], [at equal $Lambda$, $p$ = 0.5–4 moves f' by −55 to +56 cents; the exponential form lowers the middle partials by 5 dB],
  [convenient description], [$(Lambda, p)$, or $(h, x_h)$], [$(Lambda, p)$ ↔ rim angle and throat shape],
)

- $phi_p$, the inverse-power bell form rewritten in terms of the end diameters, is one family containing the log form ($p -> 0$), the exponential form ($p -> infinity$), the power form ($-1 < p < 0$) and the straight line ($p = -1$),
  and it coincides with the set of all shapes with constant $-phi''\/phi'^m$.
- Choosing a functional form means choosing a distribution of the slope decay rate $lambda(u)$, and the $phi_p$ family moves this distribution with one parameter $p$.
  $Lambda$ is the total slope decay and serves as a measure of the bulge size ($h approx Lambda\/8$).
- The log form ($mu$ constant) and the exponential form ($lambda$ constant) are dual to each other, with the hyperbola in between (self-dual). Allowing $p < -1$, concave shapes with the decay concentrated at the exit (such as the quadratic) come from the same formula.
- When a shape is fixed by the end diameters and one intermediate diameter, $p$ need not be fixed for a mouthpipe (the shape barely changes), but must also be fixed for a bell. This difference is explained by the size of $Lambda^2\/(p+1)$ in @eq-expand (@sec-small).
- The horn function of the Webster equation can be written with the slope decay rate as $U = -(lambda\/L)(D'\/D)$, zero for a cone ($lambda = 0$).
  It forms a deep well at the entry of the mouthpipe and a barrier at the rim of the bell, and the trends of the bell's pitch and peak heights are explained by the height of the barrier and the positions of the turning points.
- The pitch changes of the mouthpipe are explained by the area perturbation from the Rayleigh quotient of the Webster equation, $delta k\/k = integral delta S (P'^2 - k^2 P^2) dif x \/ (2k^2 integral S P^2 dif x)$.
  The bulge lies on the pressure-antinode side for the low partials and on the particle-velocity-antinode side for f', so the low partials go down and f' goes up. The effect of $p$ comes from moving the bulge over this sensitivity distribution.
