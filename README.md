# meo — personal site

Minimal light-only personal site for **meo** on a solid white background: a pixel-art Vitebsk embankment banner that follows the visitor's local clock, plus static About and Projects panels.

Pure HTML + CSS + JS. No framework, no bundler, no build step.

## Files

- `index.html` — the whole page: banner, sidebar, About/Projects panels, footer.
- `styles.css` — Material 3 Expressive orange palette (light only, solid white background), layout, responsive rules, dash-dot focus ring. No transitions or CSS animations.
- `app.js` — hash panel switching and the local-clock banner crossfade. No reduced-motion branch.
- `assets/banner/` — four 8-second 1280×720 loops (`dawn`, `day`, `dusk`, `night`) in WebM (VP9) + MP4 (H.264), each with a WebP poster.
- `tools/banner.py` — draws the banner entirely in code with Pillow and encodes it with ffmpeg.
- `favicon.svg` — pixel `m` mark.
- `.github/workflows/pages.yml` — GitHub Pages deployment workflow.

## Preview locally

```sh
python3 -m http.server 8000
# open http://localhost:8000
```

Opening `index.html` directly from disk also works (the Google Fonts CDN is the only external asset besides project links).

## Banner

- 320×180 logical pixels, upscaled ×4 (nearest neighbour) to 1280×720, 96 frames at 12 fps.
- Phase anchors in local time: `00:00` night → `05:00` dawn → `08:00` day → `17:30` dusk → `20:30` night. Adjacent phases are interpolated linearly and the banner updates once a minute.
- Only the current phase and the next phase are loaded, into two `<video muted playsinline loop preload="none">` layers. Both play at the same `currentTime`; opacity is set from the phase weights.
- If playback fails or is blocked, the correct phase poster stays visible.
- All motion (water ripples, cloud drift, star twinkle, boat bob, funnel smoke) is generated procedurally; nothing is sampled from photos or generated images in the shipped banner.

### Rebuilding the banner

Requires Python 3 with Pillow and `ffmpeg` with `libvpx-vp9`, `libx264`, and `libwebp`.

```sh
python3 -m pip install -r tools/requirements.txt
python3 tools/banner.py             # full rebuild (~1 minute), writes assets/banner/
python3 tools/banner.py --preview 0 # 1280×720 stills in /tmp/opencode/banner/preview/
```

The four mood-board images used while choosing layout and colours lived only in `/tmp` and are not part of the repository or the page weight.

## Design notes

- Palette: Material 3 Expressive light tokens derived from the orange seed `#FF9800`, with a solid white page background (surface `#ffffff`, primary `#8a5000`, primaryContainer `#ffdcbe`, warm off-white cards and button surfaces). Every visible accent, icon and dot uses the orange primary/secondary tones; the generated neutral-tertiary tokens stay unused. Light theme only; no toggle, no settings, no `localStorage`.
- Type: headings (h1–h3: panel titles and project names) use Google Sans Code; body copy, nav, captions, buttons and footer use Google Sans (the © line in the footer uses Google Sans Code).
- Shape: banner 28 px, cards 20 px, buttons 12 px, active nav item is underlined text without a chip.
- Motion: no CSS `transition`, `animation`, or `@keyframes`. Hover/focus change colour instantly and panels switch instantly. The banner video is the only moving element.
- Focus: `:focus-visible` draws a dash-dot ring from a 9-sliced inline SVG tile via `border-image`; headings focused by panel switching use `tabindex="-1"` without a ring. Forced-colors mode falls back to a native outline.
- Without JS both panels are visible in order and the static poster is shown.
- No decorative borders: cards, buttons, icon tiles and the banner are separated by surface tones only. The dash-dot `:focus-visible` ring is kept for keyboard users.
- Project actions and the external GitHub link use Material Symbols Rounded icons (`folder_code` for Repository, `download` for Download, `open_in_new` for the GitHub link), loaded from the same Google Fonts request as the text fonts.
- Layout: single-screen viewport (`100dvh`) with JS, so no vertical scroll on desktop and common phone sizes. On desktop with enough height (≥768 px) the page follows the wireframe grid: a full-column 16:9 banner, then a narrow nav column (selected item underlined, no chip) beside the content column, with the contact buttons at the bottom right. On shorter desktop windows and phones the banner keeps 16:9 and scales down with viewport height so the content still fits; project cards sit in two columns on desktop and stack on mobile. Without JS the page is not height-locked. At ≤760 px the sidebar becomes a horizontal nav above the content.

## GitHub Pages

`.github/workflows/pages.yml` publishes the repository root as a static site with GitHub Actions on every push to `main` (and on manual dispatch). All asset paths are relative, so the same files work at `https://meoteq.github.io` (repository `meoteq.github.io`) and under any project path or custom domain.

One-time setup:

1. Create an empty **public** repository `meoteq.github.io` on GitHub (no README, no .gitignore, no license).
2. In the repository open **Settings → Pages → Build and deployment** and set **Source** to **GitHub Actions**.
3. Push the local `main` branch with the `origin` remote pointed at `git@github.com:meoteq/meoteq.github.io.git` (or use HTTPS).
4. The workflow builds nothing and uploads the repository root; the site appears at `https://meoteq.github.io/` once the run finishes.

If a workflow run starts before step 2, open the failed run and use **Re-run all jobs** after enabling Pages.

## References

The embankment scene follows these Wikimedia Commons photos of Vitebsk as mood boards for composition and colour (no photographic or generated pixels are shipped; the banner is drawn from scratch in code):

- “Kirov Bridge in Vitebsk from northwest in 2016” — tjabeljan, CC BY 2.0.
- “Dvina-vitebsk” — Andrey Schelkunov, CC BY-SA 3.0.
- “View from the bridge over Dźvina to the west bank in Viciebsk at night” — Andrej Kuźniečyk, CC BY-SA 3.0.
- “Віцебск. Краявіды. 2019 30” — alarmout, CC BY-SA 3.0.
