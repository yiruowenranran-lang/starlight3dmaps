# v6 notes — remove cinematic lighting + add windows
Date: 2026-12-05 Asia/Shanghai

## Request
1) 把光影去除 — strip volumetric/god-ray mood lighting  
2) 加入窗户 — cut real windows through interior + exterior

## Backup
- `/workspace/cathedral-hall/v5-backup/gothic-cathedral-hall.blend`

## Lighting changes
- Deleted `VolumeDomain`, all `GodSpot*`, `SacredSun`, `WinShaft*`, `VaultCoolFill`, `WallDetailLight`, `ExtFill`.
- Forced `HazeV2` density → 0 (no object uses it now; world Volume unlinked).
- Added neutral white `V6Key` / `V6Fill` / `V6Rim` AREA + `V6Sun`; dimmed leftover WinFill/AisleFill; cool-white world (~0.65–0.7 strength).
- Preview lighting is even/readable, not Temple-of-Time theatrical. GLB still exports simple lights (no volume mesh).

## Window changes
- Boolean cuts on `ExtShell` for side lancet bays + clerestory row; facade niches/glass.
- Interior: replaced solid `WallL/R`, `AisleSolidL/R`, `WallUpperL/R` with **segmented pierced walls** (gaps at lancet Y = 8.15…33.35) after boolean proved unreliable on those meshes.
- Removed solid hole-filling frames (`V6ExtFrame*`, old `WinFrame*`, `WinHood*`).
- Thin jambs/sills/lintels/mullions + `ClearGlassV5` panes (`V6ExGlass*`, `V6InGlass*`, clerestory/facade glass).

## Iterations
- `iter1-*`: lights stripped; first window attempt (solid frames filled holes; interior booleans weak).
- `final-*`: open frames + re-cuts; exterior openings readable as dark bays.
- `fix-*`: pierced interior walls; published to `preview/preview-*.png`.

## Leftovers (honest)
- Exterior openings are simple rectangular voids + thin frames — not ornate Gothic tracery; peach cladding still weak at distance.
- Base/eave black seams reduced but may still show in places.
- Interior windows exist as wall gaps + glass, but from the hero nave camera they can still be partly occluded by compound piers/arcade; not as obvious as a photoreal cathedral bay.
- No volumetric fog in the .blend now; any “haze” in noisy PNGs is grain/warm albedo, not Principled Volume.
- Full GLB ~104 MB; compressed ~16 MB.
