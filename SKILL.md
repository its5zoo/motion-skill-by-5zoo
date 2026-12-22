---
name: motion-skill-by-5zoo
description: Direct and render original motion design for 5zoo reels, product launches, identity films and screen demos. Use when a user mentions a 5zoo study ID, asks for their learned reel style or wants to apply the motion of their video references to new footage, kinetic text, UI, transitions or logo animation.
---

# Motion by 5zoo

Turn a brief and new assets into a sequence with one continuous visual anchor. Choose a movement for its job. A cursor can become a hub, a letter can become a mask and a physical gesture can hide a cut.

## Choose the move

1. Read the brief, supplied footage and usable audio. Identify the single claim, hero object, desired duration, language and output shape. Preserve requested specs. For an unspecified short reel start at 9:16, 30 fps and 10 seconds.
2. Resolve named studies in the [motion index](references/motion-index.md) by searching for the two-digit heading. IDs follow the original archive order. Resolve 35 to 12, 54 to 05 and 56 to 16. Read the **Rebuild** paragraph and the observed sequence for each selected entry.
3. If the brief gives no IDs, choose one main row below and one supporting move. Use the fewest moves that explain the idea. Preserve an element across scene boundaries.
4. Read [Timing and implementation](references/timing.md) for the chosen families. Convert the movement to local keyframes and adapt the composition to the new material. Treat sampled landmarks as approximate evidence and authored parameters as starting values.

| Intended moment | Try | Carry into the next scene |
| --- | --- | --- |
| Change scene inside a word, field or shape | 01, 13, 44, 57 | Centre of the counter or mask |
| Establish identity across cuts | 03, 08, 28, 63 | Same silhouette and optical size |
| Explain an action on a filmed device | 04, 16, 39, 65 | One pinned instruction or a gesture |
| Support a claim with measured data | 05, 21, 41 | A real value, tag, or unit dot |
| Travel through space | 06, 30, 32, 40 | Vanishing point or foreground edge |
| Turn one action into many results | 07, 22, 52, 70 | Click point or open centre |
| Make a small control understandable | 10, 14, 33, 55, 68 | Cursor, caret or active row |
| Make a short phrase carry the cut | 12, 15, 36, 46 | Baseline or shared strokes |
| Draw a path into the result | 29, 38, 47, 59 | Tip of the moving path |

## Direct and build

- Map each beat to a start frame, end frame, layer, pivot, transform, easing, sound cue and final reading hold. Fit the shot to the dialogue first. Use actual audio transients as candidates for the big changes. Leave quiet gaps between them.
- For an app launch, try a typed need, the action, visible proof and a held signature. For identity work, try a shape, registered cuts across real materials and a quiet lockup. For a tutorial, show the target before moving the pointer and let the viewer see the result.
- Keep text in the user's language. Use short clauses, an accent reserved for the active item and a clear background under captions. Use shaped text runs for connected scripts and split only valid grapheme clusters. Keep text descriptions out of the exported frame unless requested.
- Use supplied footage, original assets and factual product values. Preserve real screen content and voice. Keep assets local unless sharing is requested. Never embed reference source files or their private filenames in a public project.
- When asked for a video, create and render it. Work inside the existing animation stack when available. Implement the chosen index entry directly for custom scenes. For a starting composition use [scripts/render.py](scripts/render.py) with Python 3.10+, Pillow 10+ and FFmpeg on PATH. Resolve paths from this skill directory and write into the user's project or output directory.

```bash
python scripts/render.py --ids 01,07,15,47 --words "Motion|in|sync.|5zoo" --size 1080x1920 --seconds 2.5 --output proof.mp4
python scripts/render.py --input take.mp4 --ids 04,33,47 --words "Choose a clip|Create|Studio" --seconds 3 --output edit.mp4
```

The script routes IDs to nine reusable motion templates with some variants. It draws original demonstration graphics and centre-crops a single optional base video. The base video's audio passes through by default. An explicit `--audio` file replaces it. Each scene lasts `--seconds`; a shorter input can end the output early. Use `--font` for a suitable font and `--accent` for a hex colour. The example type arc works with simple Latin characters. For other scripts, use a shaping-aware layout and animate words as groups. For a specific reconstruction, adapt the family function, assets, timings and layers to the selected **Rebuild** instructions.

## Verify before delivery

Check the first frame, fastest change, text hold, last frame and transitions at speed. Look for clipped words, weak contrast, broken pivots, accidental flashes, repeated frames and dialogue drift. Use a gentler cut if rapid polarity changes distract. Confirm playable audio when expected, dimensions, frame rate, duration and an intentional final hold. Deliver the render with editable source if requested and identify the study IDs used. If only a plan is requested, give the shot timings and actions. State any missing inputs or unverified details clearly.
