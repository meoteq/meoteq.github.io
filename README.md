# meo

Source for [meoteq.github.io](https://meoteq.github.io), a personal site for meo: a pixel-art Vitebsk embankment banner that follows the visitor's local time, with About and Projects panels below.

Plain HTML, CSS and JavaScript. No framework, bundler or build step.

## Preview locally

```sh
python3 -m http.server 8000
# open http://localhost:8000
```

Opening `index.html` from disk also works. Google Fonts is the only external asset; everything else is in this repository.

## Files

- `index.html`: page markup for the banner, nav, About and Projects panels, and footer.
- `styles.css`: layout, light Material 3 palette, responsive rules and focus styles.
- `app.js`: hash panel switching, desktop fit zoom and the local-clock banner.
- `assets/banner/`: four 8-second 1280×720 loops (`dawn`, `day`, `dusk`, `night`) as WebM (VP9) and MP4 (H.264), each with a WebP poster.
- `tools/banner.py`: draws the banner with Pillow and encodes it with ffmpeg.
- `favicon.svg`: pixel `m` icon.
- `.github/workflows/pages.yml`: GitHub Pages deployment workflow.

## Banner

The banner is drawn procedurally in `tools/banner.py`: a 320×180 canvas scaled 4× with nearest-neighbour to 1280×720, with four 8-second loops (96 frames at 12 fps) for night, dawn, day and dusk.

Phases follow the visitor's local clock, switching at 00:00, 05:00, 08:00, 17:30 and 20:30. During transitions the adjacent loops crossfade; the page loads only the current and next phase. Video is served as WebM (VP9) with an MP4 (H.264) fallback, and a WebP poster stays visible if playback is unavailable.

Water ripples, clouds, stars, the boat and its smoke move inside the generated frames. The banner comes from code alone; no photographs or AI-generated images are used.

### Rebuilding the banner

You need Python 3 with Pillow (`tools/requirements.txt`) and ffmpeg with `libvpx-vp9`, `libx264` and `libwebp`.

```sh
python3 -m pip install -r tools/requirements.txt
python3 tools/banner.py              # full rebuild (~1 minute), replaces assets/banner/
python3 tools/banner.py --preview 0  # 1280×720 preview stills
```

`--preview` accepts one or more frame numbers and skips encoding entirely.

## References

The composition and colours of the embankment started from these Wikimedia Commons photos of Vitebsk. The banner is drawn from scratch in `tools/banner.py`, and no photo pixels are used on the site. The gray-beige page background (`#f6f5f0`) and desktop fit-zoom approach reference [lazyexec.dev](https://lazyexec.dev).

- “Kirov Bridge in Vitebsk from northwest in 2016” by tjabeljan, CC BY 2.0.
- “Dvina-vitebsk” by Andrey Schelkunov, CC BY-SA 3.0.
- “View from the bridge over Dźvina to the west bank in Viciebsk at night” by Andrej Kuźniečyk, CC BY-SA 3.0.
- “Віцебск. Краявіды. 2019 30” by alarmout, CC BY-SA 3.0.
