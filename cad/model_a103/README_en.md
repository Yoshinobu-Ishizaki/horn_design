# model_a103

Last updated: 2026-12-27

[日本語](README.md) | English

![model_a103 front view](model_a103_view.webp)

A 3D model of an F/B♭ full double horn, made to learn the tube layout (the layout pattern) of the Gebr. Alexander model 103 horn. Every part, from the tubes, valves, slides, braces and levers to the mouthpiece, is written as Python code ([build123d](https://github.com/gumyr/build123d)).
Declared complete on 2026-12-19 (tag `model_a103-completed`).

The image above is a view from the −Z side (drawn with `cad/model202611/render/snapshot.py`), with the mouthpiece inserted and all slides pushed in.

One turn about the Y axis ([rendered with Blender](../model202611/render/README.md)):

![model_a103 turntable](model_a103_turntable.webp)

## About this model

- **This is a learning exercise, not a copy.**
  - What was learned from the 103 is only the layout pattern: how the four valves are arranged, where the fourth rotary valve sits, and how the tubes are routed. The reference was publicly available photographs, and the dimensions are rough readings from those photographs.
  - The bore profile (mensur), bell, mouthpipe, rotors, slides, braces, levers and other parts are this repository's own designs (the common parts under `cad/` and model202611).
  - No drawings or measurements of the 103 were used. The model does not reproduce the acoustics or dimensions of the 103.
- With respect to Gebr. Alexander and the craftspeople who have built the 103. Its layout, played by so many horn players over many years, is full of ingenuity in fitting the tubing into a limited space, and drawing it out on my own was the best lesson.
- The company and model names are given only to credit the source of the study. This model is not affiliated with, endorsed by or supported by Gebr. Alexander.

## Overall length

Centerline lengths per part are tabulated in [bb_lengths.csv](bb_lengths.csv) (B♭ horn) and [f_lengths.csv](f_lengths.csv) (F horn), measured from the mouthpiece rim to the bell rim with the slides pushed in (pull 0).
These tables are from 2026-12-17; the mouthpipe has changed since, so they differ slightly from the current shape. Checking and adjusting the overall length is still open ([TODO.md](TODO.md)).

## Showing the model

Install [uv](https://docs.astral.sh/uv/) and run `uv sync` at the repository root. Start the viewer and its backend as described in the [model202611 README](../model202611/README.md#モデルを組み立てて表示する).

```bash
uv run python cad/model_a103/ocp/model_a103.py            # show the whole instrument in OCP CAD Viewer
uv run python cad/model_a103/ocp/model_a103.py --press    # with the fourth lever pressed
```

- Intermediate shapes are cached in `output/cache/` and read from there next time. The first build with an empty cache takes a while.
- The assembly itself is in `ocp/valve_layout.py`. Other scripts import it, so it keeps that name.

## Folders

| Path | Contents |
|---|---|
| `ocp/model_a103.py` | Entry point that shows the whole instrument |
| `ocp/valve_layout.py` | Assembly: four valves, body, bell, mouthpipe, slides, braces, levers, mouthpiece |
| `ocp/valve4.py` | Fourth rotary valve (single level, six ports) |
| `ocp/tubes.py`, `ocp/slides.py`, `ocp/mouthpipe.py`, `ocp/bow_plane.py` | Tubes (B♭ tubes, F tubes, branch 2), F and main slides, mouthpipe centerline, bow planes |
| `mouthpipe_assy/` | Mouthpipe water key |
| `tools/` | Length tally (`bb_length.py`), mouthpipe centerline construction |
| `worklog.md` | Work log (Japanese) |

The common parts (`cad/bell03`, `cad/valves`, `cad/bows`, `cad/rotor`, `cad/mouthpiece`, ...) are directly under `cad/` and shared with [model202611](../model202611/README.md).
