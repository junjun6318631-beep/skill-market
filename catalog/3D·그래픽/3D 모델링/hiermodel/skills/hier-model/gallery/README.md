# Style gallery

One showcase model per style, built with this plugin by zone-builder subagents (1000-1500 parts
each), so a style can be picked by looking at a real result instead of a description. Each folder
is a normal model directory: `model.json` (the spec, with proxies), `zones/*.py`, and
`preview.jpg` (Cycles render; `gallery_sheet.jpg` shows all of them). Rebuild or open one with:

```
hm.py assemble gallery/<style> --render --export glb,html
hm.py init <new_dir> --example gallery/<style>     # start a new model from it
```

| style | showcase | parts | subject |
|---|---|---|---|
| `dark_fantasy` | ruined Gothic chapel with a kneeling knight statue | 1251 | building |
| `hard_surface_real` | six-wheeled armoured recon rover | 1327 | machine |
| `hand_painted` | fantasy village blacksmith's forge | 1083 | building |
| `low_poly` | floating-island camp diorama | 1053 | nature |
| `cel_anime` | countryside bus stop, summer anime look | 1085 | building |

Not built yet: the other 16 styles. Add one the same way (spec with proxies -> `hm.py blueprint`
-> one builder per zone -> assemble) and add a row here.

What the builds taught (for writing specs):
- Scenes of many props (camp, yard, dock) end up 75-90% small parts; that is right for a
  diorama. Give such zones one or two large masses (a plinth, an awning, a rock) on purpose.
- Proxies for open structures (a shelter, an archway, a yard) should be the solid parts (posts,
  roof slab, walls), not one box around the empty space.
- Put a hanging sign or anything else that crosses a zone boundary into the zone whose bbox
  contains it, or widen that bbox.
