from app.models import FeedSource

FEED_SOURCES: list[FeedSource] = [
    FeedSource(
        id="bwf",
        name="BWF",
        url="https://bwfworldtour.bwfbadminton.com/feed/",
        publisher_url="https://bwfworldtour.bwfbadminton.com/",
    ),
    FeedSource(
        id="badzine",
        name="Badzine",
        url="https://www.badzine.net/feed/",
        publisher_url="https://www.badzine.net/",
    ),
    FeedSource(
        id="olympics-badminton",
        name="Olympics Badminton",
        url="https://olympics.com/en/news/tag/badminton/rss",
        publisher_url="https://olympics.com/en/news/tag/badminton",
    ),
]
