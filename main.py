from datetime import datetime, timedelta
from dateutil import parser
import json
from pathlib import Path
import re

import feedparser
from markdownify import markdownify as md
from pydantic import BaseModel

feedparser.USER_AGENT = "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/139.0.0.0 Safari/537.36"


class Enclosure(BaseModel):
    href: str
    length: int
    # rel: str
    # type: str


class Episode(BaseModel):
    id: str
    title: str
    subtitle: str | None
    description: str
    episode: int | None
    season: int | None
    duration: int
    timestamp: str
    explicit: bool = False
    published: datetime
    enclosure: Enclosure


def dt(seconds: int, minutes: int = 0, hours: int = 0) -> int:
    return timedelta(hours=hours, minutes=minutes, seconds=seconds).total_seconds()


def duration_to_sec(duration: str) -> int:
    d = [int(d) for d in duration.split(":")]
    # d.reverse()
    match d:
        case [s]:
            d = dt(seconds=s)
        case [m, s]:
            d = dt(seconds=s, minutes=m)
        case [h, m, s]:
            d = dt(seconds=s, minutes=m, hours=h)
    return d


def sec_to_duration(sec: int) -> str:
    time = str(timedelta(seconds=sec))
    return re.sub("^0+:", "", time)


def fetch(url: str, slug: str):
    feed = feedparser.parse(url)
    with open(Path("raw") / f"_{slug}.json", "w") as fp:
        json.dump(feed, fp, indent=2, ensure_ascii=False, sort_keys=True)

    res = []
    entries = [entry for entry in feed.entries if entry.itunes_episodetype == "full"]
    for entry in entries:
        try:
            content_html = [
                content.value
                for content in entry.content
                if content.type == "text/html"
            ] or [entry.content[0].value]
            content_html = content_html[0]
        except Exception:
            content_html = entry.summary

        subtitle = entry.subtitle if hasattr(entry, "subtitle") else None
        episode = (
            int(entry.itunes_episode) if hasattr(entry, "itunes_episode") else None
        )
        season = (
            int(entry.itunes_season) if hasattr(entry, "itunes_season") else None
        )
        explicit = (
            bool(entry.itunes_explicit) if hasattr(entry, "itunes_explicit") else False
        )
        enclosure = [link for link in entry.links if link.rel == "enclosure"][0]
        duration = duration_to_sec(entry.itunes_duration)
        timestamp = sec_to_duration(duration)

        data = Episode(
            id=entry.id,
            title=entry.title,
            subtitle=subtitle or None,
            description=md(content_html or "").strip(),
            episode=episode,
            season=season,
            duration=duration,
            timestamp=timestamp,
            explicit=explicit,
            published=parser.parse(entry.published),
            enclosure=enclosure,
        )

        res.append(data.model_dump())

    with open(Path("data") / f"{slug}.json", "w") as fp:
        json.dump(res, fp, ensure_ascii=False, indent=2, default=str)

    return res


def main():
    podcasts = [
        ("a-bit-of-optimism", "https://feeds.simplecast.com/mDS2jisg"),
        ("change-signal", "https://feeds.megaphone.fm/changesignal"),
        ("choiceology", "https://feeds.schwab.com/choiceology"),
        ("date-to-lead", "https://feeds.megaphone.fm/daretolead"),
        ("rethinking", "https://feeds.acast.com/public/shows/675858676d1777b3683ec351"),
        ("next-big-idea", "https://feeds.megaphone.fm/LI1683199352"),
        ("next-big-idea-daily", "https://feeds.megaphone.fm/LI6195939129"),
    ]
    for slug, url in podcasts:
        try:
            fetch(url=url, slug=slug)
        except TypeError as err:
            print(f"[{slug}] {err}")


if __name__ == "__main__":
    main()
