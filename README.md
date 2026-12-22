# CutStudy · Motion Skill by 5zoo

Build reusable editing styles from several finished videos, then cut new footage with the saved profiles. The studio runs on your computer. The editing engine uses Python, NumPy, OpenCV and FFmpeg. A paid AI service, API key and dedicated GPU are unnecessary.

## First edit

On GitHub, choose **Code → Download ZIP** and extract it, or clone the repository.

```bash
git clone https://github.com/its5zoo/motion-skill-by-5zoo.git
cd motion-skill-by-5zoo
```

For a collection of 70 videos, group similar edits first. Give fast product ads, motion-design demos and talking-head clips their own profiles. Try one small group, preview an edit and add more examples from that group. The [folder workflow](#for-a-large-library) can process a whole collection directly on disk.

## Start on Windows

1. Install [64-bit Python 3.12](https://www.python.org/downloads/windows/) with the Python launcher. Extract the complete project into a writable directory such as `C:\Projects\CutStudy`.
2. Double-click **start-windows.bat**. The first run creates a virtual environment and installs dependencies. Keep the terminal open. If the browser does not open, visit [the local studio](http://127.0.0.1:7864).
3. Click **Add reference videos**. Start with 3–10 finished videos of one style. For example, keep fast product reels and slow travel films in separate profiles. Enter a name such as `product-reels`, then select **Learn style**.
4. Review the estimated shot lengths. If the app reports zero cuts for a fast reel, try references with clearer changes between shots. Use more than one reference to avoid copying the rhythm of just one video.
5. Add raw clips separately. For a first run, try 30 seconds of usable footage for a 15-second montage. Add your music, pick the canvas and **360p** for a quick draft, then select **Render video**.
6. Watch the preview. Change the variation seed to try another selection or adjust cut frequency and colour strength. Keep the settings and seed when switching to HD. Use **Download MP4** or open `data/renders`.
7. Reopen the studio to use your saved profile on another project. Press Ctrl+C in the terminal when done.

For automatic speech captions, close the studio, run **enable-captions.bat**, restart, choose **Talking head**, then open **Motion, colour & captions** and select **Auto · Whisper**. Whisper Base downloads once at first use. Speech processing runs locally. Review names, mixed-language text and timing before posting. You can instead supply a UTF-8 SRT timed to the finished edit. Both options burn the captions into the video and save an SRT copy.

## For a large library

Keep three separate folders for finished edits, fresh footage and exports. After the Windows launcher sets up Python, use PowerShell inside the project folder. Change the paths to your own. These commands read the media directly, avoiding temporary browser copies.

```powershell
.\.venv\Scripts\python.exe -m cutstudy learn data/profiles/reels.json "D:\Video\FinishedReels"
.\.venv\Scripts\python.exe -m cutstudy render data/profiles/reels.json "D:\Video\Raw" --song "D:\Music\track.mp3" --seconds 15 --shape portrait --size 720 --out "D:\Exports\reel-01.mp4"
```

The folder scan includes subfolders. The learner skips identical files and caches measurements by file content. To include more references later, run learn again on the expanded folder with a new profile name. Unchanged references reuse their cached measurements. Profiles saved in `data/profiles` appear in the studio after a refresh. Use short filenames with letters, numbers, underscores or hyphens.

For interviews, pass clips in speaking order or use a folder with numbered files. Set a cap long enough to finish the sentence. Add `--no-trim` to keep quiet sections.

```powershell
.\.venv\Scripts\python.exe -m cutstudy render data/profiles/reels.json "D:\Interview\01.mp4" "D:\Interview\02.mp4" --mode speech --shape landscape --seconds 90 --captions whisper --out "D:\Exports\interview.mp4"
.\.venv\Scripts\python.exe -m cutstudy render --help
```

## macOS or Linux

Use Python 3.11 or 3.12. The platform-specific imageio-ffmpeg wheel normally provides FFmpeg. An external FFmpeg build should include libx264, AAC and the subtitles filter for caption rendering.

```bash
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
python studio.py
```

For optional automatic captions run `python -m pip install "faster-whisper>=1.1,<2"` in that environment. Use `python studio.py --port 7870` if the default port is busy.

## What the profile learns

| Signal | Implementation | Practical limit |
| --- | --- | --- |
| Rhythm | Fit weighted ridge regression to log shot lengths over relative video position. Each edited reference contributes equal total weight. | Samples at 15 fps. Flashes, fast pans and low-contrast cuts can confuse the detector. |
| Music | Measure how many cuts land within 85 ms of an audio accent. Move new cuts towards nearby transients. | Speech and percussion can both trigger accents. There is no full beat grid or song structure model. |
| Transitions | Estimate hard cuts, short dissolves and dips to black from neighbouring frames. | Complex wipes, masks, motion graphics and compositing are outside this version. |
| Camera motion | Track features with optical flow. Estimate relative scale and changes in motion. Sample similar examples from the same section of the edit. | Motion in the actual scene can resemble a zoom or speed ramp. Controls allow overrides. |
| Colour | Transfer a bounded fraction of the reference brightness, contrast and colour statistics in Lab space. | Scene content affects the estimate. Use SDR footage and reduce strength if skin tones shift. |
| Captions | Estimate the position and size of bright text bands. Use fresh speech transcription or an SRT and render outlined text. | Exact fonts, animated words and original caption wording are not recovered. |

The learned skill is a JSON profile with regression weights and measured examples. CutStudy trains the pacing model locally. Other effects use signal measurements and rules. Whisper is a separate pretrained model. No reference frames or music are inserted into your output.

**Montage** ranks source windows using motion, detail, exposure, existing cuts and past use. Music replaces clip sound in this mode and enables speed ramps. Without music the app uses the original clip sound. Check for reused sections when footage is scarce. The selection algorithm has no understanding of the story, faces or subject importance.

**Talking head** preserves input order and speech rate. Optional silence trimming uses audio energy, which can cut soft words. Music is mixed quietly underneath. This mode uses cuts between takes and keeps style-based colour, zoom and caption placement. The duration cap can end mid-sentence.

Output is a centre crop at 30 fps with H.264 video and 48 kHz stereo AAC. Choose portrait, landscape or square. The limit per render is 180 seconds. A timeline JSON lists the source names, in-points in seconds, output frame positions, effects and notes. Preview framing before sharing.

## Local data

- Browser selections are copied to a local temporary directory until the server exits. Use the command line for multi-gigabyte collections. Browser mode accepts up to 32 GB per file and needs enough disk space for a temporary copy.
- `data/cache` stores analysis results and can be removed to force a rescan. `data/profiles` contains the reusable styles. `data/renders` contains exports, captions and timelines. Back up the profiles you want to keep.
- The server binds to 127.0.0.1 and supports a single local job. Use trusted local media. Keep this development server private. No media is sent to an external AI API. Dependency and optional model downloads need internet access.
- Exports and profiles use new names to protect existing work. After a restart, files remain in the data folder even when the preview is empty.

## Optional personal copy on GitHub

Skip this step to edit videos. The Windows publishing helper creates a separate private copy of the project. Install [Git for Windows](https://git-scm.com/download/win) and [GitHub CLI](https://cli.github.com/). From a fresh extracted copy, run **publish-private.bat**. Sign in through GitHub if prompted, check the displayed account and confirm. It stages a fixed list of project files and creates a private repository named CutStudy. The helper excludes your videos, captions, trained profiles, cache and exports.

If you already have a local Git repository, check `git status`, `git ls-files` and `git remote -v` before publishing. With the intended source already committed and no origin configured, run the following.

```powershell
gh auth login
gh repo create CutStudy --source=. --private --remote=origin --push
```

If the name is taken, choose a fresh one. If a remote was created but the push failed, check the origin and account, then use `git push -u origin main` after resolving the login or permission error. Avoid committing your personal media.

## Development and tests

Run `python -m unittest discover -s tests -v` inside the environment. The tests create temporary clips and verify cut detection, deduplication, cached measurement reuse, pacing, music accents, pause handling, motion estimation, captions, frame count and rendering without any original reference files. The optional Whisper download is outside this test suite.

- `cutstudy/style.py` measures reference videos and fits the model.
- `cutstudy/plan.py` selects the source windows and creates the frame timeline.
- `cutstudy/render.py` applies motion, transitions, colour and audio.
- `cutstudy/media.py` and `cutstudy/captions.py` provide decoding, audio analysis and subtitles.
- `studio.py` and `web/` provide the local browser interface.

For an honest evaluation, keep a few finished edits out of training. Compare typical shot lengths in the opening, middle and end, how often cuts follow the music, and whether the framing works. Review a few generated cuts before adding more examples. A consistent set of references is often more useful than a large mixed folder.
