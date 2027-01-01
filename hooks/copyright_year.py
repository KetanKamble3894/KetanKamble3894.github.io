"""Fill {year} in the site copyright line with the current year (Finland time) at build time,
so the footer never shows an old year. Every deploy rebuilds the site, so it stays current."""
from datetime import datetime
from zoneinfo import ZoneInfo


def on_config(config, **kwargs):
    text = config.get("copyright") or ""
    if "{year}" in text:
        year = datetime.now(ZoneInfo("Europe/Helsinki")).year
        text = text.replace("2026-{year}", "2026") if year == 2026 else text.replace("{year}", str(year))
        config["copyright"] = text
    return config
