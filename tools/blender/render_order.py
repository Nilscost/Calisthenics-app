"""Write the render order for a full library render and count its frames (run after poses.py wrote the joints).

    python3 tools/blender/render_order.py work/render-order [--first ids.txt]

Writes test.txt (a few clips to judge look and speed), night-1.txt (exercises the generated workouts use)
and rest.txt (the remaining library), one id per line.
"""
import json
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
WORK = os.environ.get("CALISTHENICS_RENDER_WORK", os.path.join(ROOT, "work", "clips-bakeoff"))
TEST = ["rdl-bodyweight", "superman-hold", "pushup-one-arm-elevated", "body-saw", "pullup-full"]
EXTRA_ROUTES = {"hip-bridge", "hip-thrust", "slide-hamstring", "bird-dog", "pallof-press", "hspu"}


def frames(ex):
    with open(os.path.join(WORK, ex, "joints.json")) as fh:
        data = json.load(fh)
    return len(data["frames"]) * (2 if data.get("grip_detail") else 1)


def main(argv):
    out = argv[0]
    os.makedirs(out, exist_ok=True)
    with open(os.path.join(ROOT, "content", "starter", "catalog.json")) as fh:
        catalog = json.load(fh)
    ids = [v["id"] for v in catalog["variations"]]
    used = {m["variationId"] for r in catalog["progressionRoutes"] if r["defaultPool"] or r["id"] in EXTRA_ROUTES
            for m in r["members"] if m["role"] in ("MAIN", "ALTERNATE")}
    missing = [i for i in ids if not os.path.isfile(os.path.join(WORK, i, "joints.json"))]
    ready = [i for i in ids if i not in missing]
    groups = {"test": [i for i in TEST if i in ready],
              "night-1": [i for i in ready if i in used],
              "rest": [i for i in ready if i not in used]}
    for name, group in groups.items():
        with open(os.path.join(out, name + ".txt"), "w") as fh:
            fh.write("\n".join(group) + "\n")
        print(f"{name}: {len(group)} clips, {sum(map(frames, group))} pictures")
    print("without joints:", missing)
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
