# Instagram reels

## Summary reel (under a minute)

The current cut is `pineapple-summary-reel.mp4` (54.9 s, 1080×1920, 30 fps, H.264, no audio). Without the template (just
the website, the cursor and the transitions): `pineapple-website-reel-16x9.mp4` (1920×1080) and
`pineapple-website-reel-vertical.mp4` (the site centred on black, 1080×1920), both 50.7 s, made with
`python3 summary.py /tmp/hl out.mp4 --plain` (add `--vertical` for the tall one).

Ten highlights of the live site, each showing its interaction, cut together for a 1080×1920, 30 fps reel. The whole
desktop page is in frame: every clip is recorded at 1920×1080 and laid full width across the reel over a blurred copy of
itself, under a kinetic caption. There is a title card at the start and an end card, and the transitions rotate between
a zoom-through, a whip pan and a gold light sweep.

```bash
cd pineapple/site && npm run build && npx vite preview --port 4173 &
cd ../reel
node highlights.cjs "http://localhost:4173/?quality=low" /tmp/hl     # frame-exact capture (faked page clock)
python3 summary.py /tmp/hl ../pineapple-summary.mp4                  # captions, transitions, title and end cards
```

Change the clips, timings and captions in highlights.cjs, and the title and end card text in summary.py. `REEL_W` and
`REEL_H` change the capture size; for a tall capture, add `reel` to the site URL (`?quality=low&reel`) so every scene is
drawn full-bleed instead of fitted.

## Full walkthrough (mockup)

The site in a browser mockup, header to footer, with a caption per section.

```bash
node capture.cjs "http://localhost:4173/?quality=low" /tmp/reel-frames
python3 compose.py /tmp/reel-frames ../pineapple-reel.mp4
```

Both need Playwright, Pillow, NumPy, ffmpeg and the Inter fonts.

## Presentation (hero and exploded view, 15 s)

The site full screen, presented live: the hero through all five finishes, then Inside from the nav, where the phone
comes apart into its ten layers; that exploded view dissolves into the photographed one and a real layer is pulled out.
The camera eases in on the cursor during each interaction. No captions, no window or backdrop.
`pineapple-presentation.mp4` (1920×1080) and `pineapple-presentation-vertical.mp4` (1080×1920, the site full width on
black), 15 s, 30 fps, no audio. The take also records the phone going back together and being turned by hand; this
cut leaves that out, keeping take frames 11–536, cross-fading 537–548 into 761–772, then 773 to the end. To fit 15 s,
the opening title is held 0.8 s, the hero's scroll through the five finishes plays about 1.6× and the phone coming
apart about 1.25×; the dissolve and the layer pulled out play in real time.

```bash
node presentation.cjs "http://localhost:4173/?quality=low" /tmp/pres   # one continuous take, plus take.json
python3 mockup.py /tmp/pres ../pineapple-presentation.mp4 --plain      # --vertical for 1080×1920; without --plain the
                                                                       # site sits in a browser window on a backdrop
```
