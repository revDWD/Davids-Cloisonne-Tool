# Scene contract (phase 3 prototype)

The hand-off between scene understanding (what is in the picture, what matters) and composition
(what the artist makes of it). Every style programme reads only this; it never looks at raw
pixels except to sample colour. Draft 0.1; change it here and say so.

One directory per source: `phase3/scenes/<id>/`.

- `source.png`: the picture, unchanged.
- `scene.json`: below. Coordinates are source pixels, origin top left.
- Masks: binary PNG (255 in, 0 out), same size as `source.png`, named in `scene.json`.

```jsonc
{
  "id": "leopard",
  "image_px": [2000, 1591],
  "subject": {
    "label": "leopard",               // from the detector or the user's confirmation
    "mask": "subject.png",           // the animal only (not what it stands on)
    "box": [x0, y0, x1, y1],
    "head": { "box": [..], "center": [x, y] } ,   // null if not found
    "eye": [x, y],                    // null if not found
    "facing": "left|right|viewer",
    "gaze": [dx, dy],                 // unit vector, where the animal looks; null if unknown
    "axis_deg": 0,                    // main body axis, degrees from horizontal
    "pose": "lying|standing|sitting|flying|perched|walking|other",
    "features": [ { "name": "tail|ear|leg|paw|beak|wing|antler|...", "mask_or_point": .., "why": ".." } ],
    "texture": { "kind": "spots|stripes|rosettes|fur|feathers|scales|none", "mask": "subject_texture.png", "count": 0, "size_px": [min, median, max] },
    "colours": { "main": "#rrggbb", "secondary": "#rrggbb", "accent": "#rrggbb" }
  },
  "support": { "label": "branch|log|rock|ground|water|none", "mask": "support.png", "axis": [[x, y], ..], "contact": [x, y] },
  "secondary": [ { "label": "antelope", "mask": "secondary_0.png", "boxes": [[..]], "count": 5, "relation": "prey|companion|other" } ],
  "setting": [
    { "label": "sky|tree|hills|horizon_band|vegetation|moss|water|ground|branch_other|foliage",
      "mask": "setting_sky.png", "role": "backdrop|framing|ground|field|accent",
      "depth": 0.0,                    // 0 near .. 1 far
      "area_frac": 0.0, "colour": "#rrggbb" }
  ],
  "horizon": { "y_norm": 0.0, "kind": "land|water|haze|none" },
  "light": { "kind": "sun|glow|moon|none", "position": [x, y], "colour": "#rrggbb" },
  "palette": [ { "hex": "#rrggbb", "role": "subject|support|sky|ground|accent", "area_frac": 0.0 } ],
  "depth": "depth.png",               // optional greyscale, 255 near
  "importance": [ { "ref": "subject|support|secondary[0]|setting[2]|light|horizon", "score": 0.0, "keep": "always|style|drop", "why": ".." } ],
  "notes": [ "what failed or is uncertain" ],
  "maker_inputs": { "clicks": [], "box": null, "labels_prompted": [] }   // anything a human gave
}
```

Rules:
- `importance` is the "what matters" answer: ranked, with a reason per item, and a default keep
  decision that a style may override.
- Anything a human supplied (a click, a box, a label) is listed in `maker_inputs`. Allowed: at most
  one box or a few clicks to confirm the subject (owner decision DCT17). No tracing.
- Third-party pictures (`leopard`, `squirrel`) never leave the scratchpad.
