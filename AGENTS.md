# AGENTS.md

## System diagnostics

Machine state (CPU, memory, disk, uptime, processes, ports, benchmark) is
collected only via the `system-stats` skill. Never gather these metrics
with ad-hoc shell commands; read-only: never kill processes or change
system settings.

## Weather

Weather (current conditions and forecasts) is fetched only via the
`weather` skill, which calls the Open-Meteo API through
`tools/weather/weather.py`. Never fetch weather with ad-hoc `curl` or
other services, never invent values, and never guess the user's location:
ask for the place if it is not given.
