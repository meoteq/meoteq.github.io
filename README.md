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
- `app.js`: hash panel switching and the local-clock banner.
- `assets/banner/`: four 8-second 1280×720 loops (`dawn`, `day`, `dusk`, `night`) as WebM (VP9) and MP4 (H.264), each with a WebP poster.
- `tools/banner.py`: draws the banner with Pillow and encodes it with ffmpeg.
- `favicon.svg`: pixel `m` icon.
- `.github/workflows/pages.yml`: GitHub Pages deployment workflow.

## Banner

- Logical canvas is 320×180 pixels, scaled 4× with nearest-neighbour to 1280×720. Each phase has 96 frames at 12 fps, so the four loops are 8 seconds long.
- Phases follow the visitor's local clock: 00:00 night, 05:00 dawn, 08:00 day, 17:30 dusk, 20:30 night. Between anchors, adjacent loops crossfade linearly; `app.js` checks the time once a minute.
- Two `<video muted playsinline loop preload="none">` elements hold the current phase and the next one only. They are kept in sync by `currentTime`. If VP9 fails, the player retries as MP4; if autoplay is blocked, the current phase's WebP poster stays on screen.
- Water ripples, clouds, stars, the boat and its smoke move inside the generated frames. The banner comes from code alone; no photographs or AI-generated images are used.

### Rebuilding the banner

You need Python 3 with Pillow (`tools/requirements.txt`) and ffmpeg with `libvpx-vp9`, `libx264` and `libwebp`.

```sh
python3 -m pip install -r tools/requirements.txt
python3 tools/banner.py              # full rebuild (~1 minute), replaces assets/banner/
python3 tools/banner.py --preview 0  # 1280×720 stills in /tmp/opencode/banner/preview/
```

`--preview` accepts one or more frame numbers and skips encoding entirely.

## Layout and behavior

- The page is light-only on a solid white background. The Material 3 palette is built from the orange seed `#FF9800`: dark brown text, warm off-white cards and button surfaces, orange accents. Headings and the copyright line use Google Sans Code; body copy, nav and buttons use Google Sans. Icons come from Material Symbols Rounded via the same Google Fonts request.
- There are no CSS transitions, keyframe animations or `prefers-reduced-motion` branches. Hover, focus and panel switches change state immediately; the banner video is the only moving element.
- With JavaScript, `#about` and `#projects` switch in place and the layout fits one screen (`100dvh`). The 16:9 banner shrinks on short windows so the content still fits. At 760 px and below, the sidebar nav becomes a horizontal row and project cards stack into one column; they sit in two columns on wider screens.
- Without JavaScript, both panels remain visible in document order and the banner poster stays static.
- Cards, buttons and tiles have no borders; surface tones separate them. Keyboard focus is marked with a dash-dot ring on `:focus-visible`.

## Deployment

`.github/workflows/pages.yml` deploys the repository root to GitHub Pages on every push to `main` and can also be started manually. All asset paths are relative, so the files work at the root domain or under a project path.

The repository is already set up. To recreate the setup:

1. Create a public repository named `meoteq.github.io` on GitHub.
2. Open Settings, then Pages, then Build and deployment, and set Source to GitHub Actions.
3. Push the `main` branch to `origin`.

If a run starts before Pages is enabled, enable it and re-run the failed workflow.

## References

The composition and colours of the embankment started from these Wikimedia Commons photos of Vitebsk. The banner is drawn from scratch in `tools/banner.py`, and no photo pixels are used on the site.

- “Kirov Bridge in Vitebsk from northwest in 2016” by tjabeljan, CC BY 2.0.
- “Dvina-vitebsk” by Andrey Schelkunov, CC BY-SA 3.0.
- “View from the bridge over Dźvina to the west bank in Viciebsk at night” by Andrej Kuźniečyk, CC BY-SA 3.0.
- “Віцебск. Краявіды. 2019 30” by alarmout, CC BY-SA 3.0.
