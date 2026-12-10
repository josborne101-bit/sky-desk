# Sky desk

A one-page space desk built from NASA, JPL and NOAA open data:

- **Asteroids**: close approaches over the next 60 days, plotted against the Moon's distance
- **Earth**: a draggable globe of active natural events (NASA EONET) and the latest whole-Earth photo (NASA EPIC)
- **Aurora**: the 3-day Kp forecast (NOAA SWPC) and the Kp you'd need to see aurora at your location
- **Fireballs**: every fireball in JPL's public record on a world map
- **Any date**: the closest asteroid, nearby fireballs and NASA photos for any date from 1950 to 2100

## How it works

The page (`site/index.html`) is static. It reads JSON snapshots from `site/data/`, which `tools/build.py` fetches:

```
python tools/build.py [NASA_API_KEY]
```

Without a key it uses `DEMO_KEY`, which allows only about 10 requests an hour. You can get a free key at https://api.nasa.gov. If one source fails, its previous file is kept.

To view the page locally:

```
cd site
python -m http.server 8765
```

Then open http://localhost:8765.

## Live site and daily refresh

The page is published at https://josborne101-bit.github.io/sky-desk/. The workflow in `.github/workflows/refresh.yml` runs every day at 11:17 UTC. It refetches the data, commits any changes and redeploys the site. You can also run it by hand from the Actions tab. If you add a repository secret named `NASA_API_KEY`, the refresh uses that key instead of `DEMO_KEY`.

## Sources

JPL SBDB close-approach and fireball APIs, NASA EONET v3, NASA EPIC, NASA DONKI (geomagnetic storms), NOAA SWPC planetary K-index forecast. The world map is from `world-atlas` (Natural Earth, 110m). Asteroid sizes are estimated from absolute magnitude, assuming albedo 0.14.
