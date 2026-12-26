# Anatomical figure

`human.npz` holds the skin mesh, joint positions and rig weights that `human_body.py` wraps around our clip joints.

Source: MakeHuman base mesh, three body-shape targets and the default rig weights from
https://github.com/makehumancommunity/mpfb2 (`src/mpfb/data`). Those assets are released under CC0 1.0 (public domain
dedication; see part C of that repository's LICENSE.md). No program code from that project is used.

`build_human.py` rebuilds the file from the downloads: it keeps the skin only, blends a neutral athletic adult, smooths
away facial and sexual detail, and reduces the weights to the bones we pose.
