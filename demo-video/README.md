# Demo video (Remotion)

A 40-second walkthrough, built from the collector's real outputs: the file list, counts and results come from
`../out` and `../results` via `prep.py`, and the review scene embeds the real `review.html` (forced to light mode with `?scheme=light`).
Nothing is typed in by hand, so re-running the collector and re-rendering keeps the video honest.

```bash
npm install
npm run render      # runs prep.py, then renders out/demo.mp4 (1920x1080, 30 fps)
npm run studio      # preview and edit in the browser
```

`remotion.config.ts` uses Chrome for Testing (`setChromeMode`), which downloads its own Chrome on first render.
The video is shown in the Streamlit app's "Demo video" tab when `out/demo.mp4` exists.
