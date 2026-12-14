# Demo video

A narrated screen recording of GUESS (at most 5 minutes) that you can rebuild
whenever the app changes.

```
demo/PROMPT.md        what the video should say and show, in what voice; the action vocabulary
demo/write-script.mjs Claude turns PROMPT.md + docs + the CHI paper into script.json
demo/script.json      scenes: narration + the actions that drive the app
demo/make-demo.mjs    narration (ElevenLabs) → recording (Playwright) → MP4 (ffmpeg)
demo/out/             guess-demo.mp4, guess-demo.srt (captions), timing.json
demo/.cache/          narration, one clip per sentence (s-*.mp3), joined per scene (scene-*.wav); editing a sentence re-sends only that sentence
```

## Requirements

- `.env` at the repository root containing `ELEVENLABS_API=...` (narration)
  and, for step 1, `ANTHROPIC_API_KEY=...`.
- ffmpeg on the PATH (`brew install ffmpeg`), and Playwright's recorder:
  `npx playwright install ffmpeg` (once).
- Chrome, used by Playwright as for the tests.

## Rebuilding after you add features

```sh
cd web
npm run demo:script        # 1. Claude rewrites demo/script.json (old one kept as script.prev.json)
npm run demo -- --dry-run  # 2. check the actions work and the pacing (silent, no narration cost)
npm run demo               # 3. the real thing → demo/out/guess-demo.mp4
npm run demo -- --captions  #    rewrite only the .srt captions for the last recording
```

- **Steering a version:** `npm run demo:script -- --notes "feature the timeline
  and presentation mode; skip the data table"`.
- **Editing by hand:** `script.json` is plain JSON, and editing it directly
  works well. Each scene is `{ id, narration, actions, pause? }`; the verbs
  are listed in `PROMPT.md`. Only changed narration is sent to ElevenLabs
  again.
- **Using Claude Code instead of step 1:** ask "follow web/demo/PROMPT.md to
  update web/demo/script.json", then run steps 2–3.
- **Voice:** set `"voice"` in `script.json`, or pass `--voice <id>` or set
  `ELEVENLABS_VOICE`. The current voice is Chris (American, `iP95p4xoKVk53GoZ742B`).
- **Pronunciation:** `"pronounce": { "Gython": "Guython" }` in `script.json`
  changes how a word is spoken; captions keep the written word.
- **Length:** the run stops if the narration is over 5 minutes
  (`--max-seconds 300`; `--force` to override). The finished length is
  printed and written to `out/timing.json`.
- **When an action fails:** the run stops and saves
  `out/failed-<scene>.png`, showing the screen at that moment. Fix the action
  (usually a selector or a menu item) and run again.

## Scenes are recorded one at a time

Each scene is its own clip, cached in `out/clips/`, and the clips are joined
with a short crossfade (`"crossfade": 0.5` seconds in `script.json`). Before a
scene is recorded, a fresh browser replays the commands (`run` actions) of the
scenes before it off camera, so it starts from the state it expects. A
scene's own `"setup"` actions also run off camera (the intro's title card).

A clip is re-recorded only when the scene, its narration, the global settings
or an earlier scene's commands change. After a change to the app itself:

```sh
npm run demo -- --scenes charts,panels   # re-record these scenes
npm run demo -- --fresh                  # re-record every scene
```

## How it works

1. Each scene's narration becomes an MP3, and its length sets the scene's
   minimum duration.
2. Each scene is recorded in a fresh browser on a private dev server (port
   5321), after the earlier scenes' commands are replayed off camera. A
   visible cursor and the title and caption overlays are injected, and the
   scene's actions run while its narration time elapses.
3. ffmpeg joins the clips with crossfades, places each scene's narration at
   its clip's start (`adelay` + `amix`), encodes H.264/AAC at 1600×900 and
   writes an SRT caption file from the narration.

The recorder reads node positions through `window.__guess`, which the app
exposes only in the dev server.
