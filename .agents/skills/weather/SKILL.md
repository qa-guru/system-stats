---
name: weather
description: Get current weather and a daily forecast (up to 16 days) for a city or coordinates from Open-Meteo via tools/weather/weather.py. Use when asked about weather, temperature, rain, snow, wind or a forecast for a place.
---

# weather

1. Take the place from the request. If no place is given, ask for it —
   do not guess the user's location.
2. Run the tool with `city` (or `latitude` + `longitude`). Use
   `mode` = `current` for "now", `forecast` with `days` for a period,
   default `both` when unclear.
3. Answer briefly: resolved place, then current conditions and/or one
   line per forecast day.

Interface (arguments, output and error format) and interpretation
rules: `knowledge/weather/weather.md`.
