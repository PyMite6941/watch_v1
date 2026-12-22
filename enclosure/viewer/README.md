# Space viewer

A 3D page that shows the whole watch from the fit check: the case, the board, every part, the battery,
the charger, and the **free space** left inside. You can:

- turn each part or group on and off, or click one to see its size, how high it stands and its closest neighbours;
- **cut** through the watch along x, y or z and slide the cut to look inside;
- **pull it apart** to see the layers;
- **measure** between two points you click;
- read the **tightest gaps** list (every pair of parts closer than 1 mm), and click a row to see just those two parts;
- drop your **own STL** on it (an edited lid, a new part) to see how it sits, with a quick gap check.

## Open it

The page reads its model from `model/`, so it needs a small web server (a browser won't let a page read files
from disk by itself). From the repo's top folder:

```
python3 -m http.server
```

then open <http://localhost:8000/enclosure/viewer/>. No install: three.js loads from unpkg.com.

Without a server, open `index.html` and drag `model/model.json` plus the `.stl` files from `model/` onto the view.

## Refresh it after a change

`model/` is written by `enclosure/fit_check/export.py`, which `sh enclosure/fit_check/run.sh` runs at the end.
Change `enclosure.scad` or the board, run the fit check, reload the page.

## How it works (for learning)

| Step | File | What it does |
|---|---|---|
| 1 | `enclosure/enclosure.scad` | OpenSCAD builds the case as solids |
| 2 | `fit_check/extract.py` | reads every footprint's place and size from the KiCad board |
| 3 | `fit_check/model.py` | turns each part into a solid with its real height (manifold3d) |
| 4 | `fit_check/export.py` | writes each solid as an STL, works out every gap under 3 mm with `min_gap`, and subtracts every solid from the inside of the case to get the free space |
| 5 | `viewer/index.html` | draws it with three.js: a clipping plane for the cut, a raycaster for picking and measuring |

The gap numbers on the right are exact (step 4). The gap check for your own STL samples points, so it is a rough guide:
for exact numbers, add the part to `model.py` and run the fit check.
