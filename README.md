Horn as Code
===

**Bore profile, impedance, CAD — every decision in code.**

*Every calculation is powered by [Claude](https://claude.com/claude-code).*

Last updated: 2026-12-27

This is a hobby project to design a horn (the so-called French horn) from start to end, with every design decision written as program code.
No hand-drawn profiles, no one-off CAD clicks: the bore is a function, the acoustics are a calculation, and the parts are scripts.
Change a parameter upstream and everything downstream is rebuilt from source.

1. Defining the bore profile (the acoustic inner diameter along the tube).
2. Calculating the acoustic input impedance.
3. Designing the parts — bell, body, slides, valve section, mouthpipe, mouthpiece, levers... — as parametric 3D models in [build123d](https://github.com/gumyr/build123d).
4. Assembling all parts into a complete instrument.

[mensur](mensur) folder contains bore profile definitions for parts such as the bell, mouthpipe and mouthpiece.

[impedance](impedance) folder contains input impedance calculations and their analysis.
The calculations use the C version of calcimp and its companion tools by the author: `imppeak` (resonance peaks), `righthand` (right-hand correction in the bell) and `men2xy` / `xy2men`. These are part of the author's [windimp](https://github.com/Yoshinobu-Ishizaki/windimp).
Other implementations of calcimp by the same author are public: [calcimp-python](https://github.com/Yoshinobu-Ishizaki/calcimp-python) (C extension for Python), [calcimpy](https://github.com/Yoshinobu-Ishizaki/calcimpy), [calcimp.jl](https://github.com/Yoshinobu-Ishizaki/calcimp.jl) and [calcimp-R](https://github.com/Yoshinobu-Ishizaki/calcimp-R).

[cad](cad) folder contains the CAD code: common parts (bell, valves, tubes, bows, ...) and the assembled models ([cad/model202611](cad/model202611/README.md), and [cad/model_a103](cad/model_a103/README_en.md), a study of the layout pattern of the Gebr. Alexander model 103, and [cad/model_horner](cad/model_horner/README.md) (in Japanese), a study of the wrap of the Kruspe Anton Horner model, and [cad/model_milano](cad/model_milano/README.md) (in Japanese), which takes only the split change valve (two rotors, one lever) from the Kruspe Milano and has its own layout — learning exercises, not copies).

[doc](doc) folder is for various documents and notes.

- Bore profile functions and the slope decay Λ ([English PDF](doc/profile_function/profile_function_en.pdf), [Japanese PDF](doc/profile_function/profile_function.pdf)): the inverse-power, log and exponential profiles as one family φ_p, the slope decay Λ as a bulge measure, input impedance of a virtual horn, and the relation to the Webster horn equation.

Acknowledgements
---

This project would not have been possible without [Claude](https://claude.com/claude-code).

It is also built on these open-source tools and libraries:

- [Python](https://www.python.org/) and [uv](https://docs.astral.sh/uv/)
- [build123d](https://github.com/gumyr/build123d), on [OCP](https://github.com/CadQuery/OCP) and [Open CASCADE Technology](https://dev.opencascade.org/)
- [OCP CAD Viewer](https://github.com/bernhard-42/vscode-ocp-cad-viewer) (ocp-vscode)
- [NumPy](https://numpy.org/), [SciPy](https://scipy.org/) and [Matplotlib](https://matplotlib.org/)
- [ezdxf](https://github.com/mozman/ezdxf)
- [marimo](https://marimo.io/)
- [Blender](https://www.blender.org/) (photorealistic renders)
