# Motion by 5zoo

Direct a new video using motion observed in **67 distinct edits** from a 70-file reference collection. Choose a study by number, give the agent new footage and specify the result. Each study describes a visual sequence, a time window, a landmark and a way to rebuild it.

[Read the skill](SKILL.md)  ·  [Browse 67 motion studies](references/motion-index.md)  ·  [Find keyframes and easing](references/timing.md)  ·  [Open the renderer](scripts/render.py)

## Make a reel

Open this folder in a coding agent with access to your project. Ask it to read SKILL.md and give it your actual product captures, copy and sound. The agent can follow the written studies to create custom animation in your project.

> Read SKILL.md. Meri app ki screen recording se 10-second vertical launch reel banao. Study 01 mein jaise letter se reveal hota hai waise start karo. Study 07 ke cards mein mere real features dikhao. Study 47 ki tarah logo draw karo. Voice clear rakhna. MP4 aur editable source do.

| What you want | Try these studies |
| --- | --- |
| A word becomes the transition | 01, 13, 44, 57 |
| Rapid identity cuts across real objects | 03, 08, 23, 63 |
| A tutorial shot on a phone or at a desk | 04, 16, 39, 65 |
| Turn a number into a picture | 05, 21, 41 |
| Travel past screens or hide a cut behind a subject | 06, 30, 32, 40 |
| Fan out cards or form a mosaic | 07, 22, 52, 70 |
| Move from a control to a working result | 10, 33, 55, 68 |
| Kinetic typography | 12, 15, 36, 46 |
| Draw a line, symbol or particle trail | 29, 38, 47, 59 |

## Render a first draft locally

Use Python 3.10 or later and FFmpeg with the libx264 encoder on PATH. Download this repository and open a terminal in its main folder. On Windows you can use `py` in place of `python`.

```bash
python -m pip install "Pillow>=10"
ffmpeg -version
python scripts/render.py --ids 01,07,15,47 --words "Motion|in|sync.|5zoo" --seconds 2.5 --size 1080x1920 --output first-reel.mp4
```

To use your own footage, place a video named `take.mp4` in your working folder and run the following command. Each phrase is paired with one ID, in order.

```bash
python scripts/render.py --input take.mp4 --ids 04,33,47 --words "Pick a clip|Create|5zoo" --seconds 3 --output my-edit.mp4
```

- The renderer starts with nine motion templates and a few variations. Different IDs can use the same base animation. Use the matching study instructions to customize the actual layers and action.
- Use `--size 1920x1080` for landscape or `--size 1080x1080` for square. A source video is cropped to fill. A short source can end the export early.
- Without input or an audio file the output is silent. With a video, source audio is retained when present. Pass `--audio music.wav` to replace it. Use a fresh output name for each export.
- Pass `--accent "#254EFF"` and `--font "path/to/font.ttf"` to adapt the look. The per-letter animation is designed for simple Latin text. Keep connected writing systems together in a shaped text layer.

## About the studies

The 67 unique edits run about 28 minutes 54 seconds. The archive also contained three exact repeats. IDs 35, 54 and 56 reuse studies 12, 05 and 16 respectively. Each unique reference was sampled throughout and inspected more densely in a short active window. Timings are approximate. The keyframes are suggested recreations. The reusable result consists of directions, examples and rendering code. No neural model was fine-tuned.

The public material excludes the original media, private filename mapping, per-clip measurement profiles and personal footage. Earlier CutStudy prototype files remain in this repository. Start with SKILL.md and scripts/render.py for the motion workflow.
