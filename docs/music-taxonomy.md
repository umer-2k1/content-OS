# Music categories

One list, one place. The API, the AI prompt, and the web UI all read this list from
`backend/app/services/music_taxonomy.py`.

## Why a fixed list

Free text produces duplicates: "lofi", "lo-fi", "chill beats", "soft". Filters stop
working. A fixed list keeps counts honest and lets the AI pick a category that the UI
already knows.

## Categories

| Slug | Label | Use it for | Examples |
|---|---|---|---|
| `instrumental` | Instrumental | No vocals, safe under speech | Piano beds, guitar loops |
| `lo-fi` | Lo-fi | Talking-head edits, calm tone | Vinyl crackle, mellow keys |
| `ambient` | Soft ambient | Narration, long b-roll | Drone pads, textures |
| `cinematic` | Cinematic | Reveals, endings, emotion | Strings, risers, hits |
| `electronic` | Electronic | Tech feel, modern cuts | Synthwave, tech house |
| `energetic` | Energetic | Hooks, montages, cuts | Dubstep, trap, DnB |
| `corporate` | Corporate | Tutorials and product videos | Ukulele, soft claps |
| `hip-hop` | Hip-hop | Punchlines, attitude | Boom bap, drill |
| `acoustic` | Acoustic | Personal, warm, calm | Guitar, piano, strings |
| `upbeat` | Upbeat | Intros, lists, light content | Pop, funk, disco |

## Rules

1. One track has one category. It lives in `music_tracks.genre`.
2. Mood is separate and free text: `energetic`, `calm`, `dark`, `uplifting`.
3. Aliases are mapped on write: `lofi` → `lo-fi`, `beats` → `hip-hop`,
   `dubstep` → `energetic`. See `normalise()`.
4. The AI receives the slug list and must choose from it. Its answer is normalised
   before it reaches the database.

## Add a category

1. Add an entry to `CATEGORIES` in `music_taxonomy.py`.
2. Add any alias to `normalise()`.
3. Add a row to this table.
4. Run `pytest` and redeploy. No migration is needed, because categories live in code.
