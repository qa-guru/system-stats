# weather reference

Data source: [Open-Meteo](https://open-meteo.com) — free, no API key.
Geocoding: `geocoding-api.open-meteo.com/v1/search`, forecast:
`api.open-meteo.com/v1/forecast`. Requires network access.

Run from the project root; args go as JSON in `TOOL_ARGS`, result prints
to stdout as JSON:

```bash
TOOL_ARGS='{"city":"Москва"}' python3 tools/weather/weather.py
```

## Arguments

- `city` — place name, resolved to the first geocoding match.
- `latitude`, `longitude` — coordinates instead of `city` (both required;
  cannot be combined with `city`).
- `mode` — `current`, `forecast` or `both`; default `both`.
- `days` — forecast days, 1..16, default 3 (today counts as day 1).
- `language` — 2-letter code for place names, default `ru`.

## Output

- `place` — resolved name, `admin1` (region), `country`, coordinates.
  Always check it: an ambiguous name may resolve to another place.
- `timezone` — local timezone of the place; all times are local.
- `current` — temperature, apparent temperature, humidity, precipitation,
  cloud cover, wind speed/direction, `weather_code` and its text
  `weather`; units in `current_units`.
- `daily` — one entry per day: min/max temperature, precipitation sum and
  max probability, max wind, `weather`; units in `daily_units`.
- Units: °C, mm, %, wind in m/s.

## Errors

- Invalid arguments — `{"error": "invalid arguments: ..."}`, exit 1;
  no request is made.
- Place not found, network or API failure — `{"error": ...}`, exit 2.
  If the sandbox blocks network access, request approval and rerun the
  same tool. Never invent weather or fetch it another way; report the
  error instead.

## Interpretation

- Mention the resolved place (city, country) so the user can spot a wrong
  match.
- Translate `weather` into the user's language.
- Highlight precipitation probability ≥ 50%, wind ≥ 10 m/s, temperature
  at or below 0 °C.
