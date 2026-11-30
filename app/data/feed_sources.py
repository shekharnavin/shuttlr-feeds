from app.models import FeedSource

# Checked 2026-11-30. The original three sources had all stopped working:
#   - BWF (bwfworldtour.bwfbadminton.com/feed/) answers 403 Forbidden,
#   - Badzine's feed stopped updating in November 2022,
#   - Olympics badminton RSS times out.
# Together that left nothing but 2022 stories in the store.
#
# Direct publisher feeds come first: they carry a summary and a photo, and
# when Google News relays the same headline, the first copy stored wins
# (ids are built from the headline), so the richer version is the one kept.
# All are badminton sections, current as of the date above.
# Google News search then adds breadth (every publisher covering badminton,
# BWF included); `aggregator=True` makes each story carry its real
# publisher's name instead of "Google News". Those have a headline only.
FEED_SOURCES: list[FeedSource] = [
    FeedSource(
        id="sportstar",
        name="Sportstar",
        url="https://sportstar.thehindu.com/badminton/feeder/default.rss",
        publisher_url="https://sportstar.thehindu.com/badminton/",
        badminton_only=True,
    ),
    FeedSource(
        id="news18",
        name="News18",
        url="https://www.news18.com/commonfeeds/v1/eng/rss/sports/badminton.xml",
        publisher_url="https://www.news18.com/sports/badminton/",
        badminton_only=True,
    ),
    FeedSource(
        id="thebridge",
        name="The Bridge",
        url="https://thebridge.in/badminton/feed",
        publisher_url="https://thebridge.in/badminton",
        badminton_only=True,
    ),
    FeedSource(
        id="indianexpress",
        name="The Indian Express",
        url="https://indianexpress.com/section/sports/badminton/feed/",
        publisher_url="https://indianexpress.com/section/sports/badminton/",
        badminton_only=True,
    ),
    FeedSource(
        id="gnews-badminton",
        name="Google News",
        url="https://news.google.com/rss/search?q=badminton+when:7d&hl=en-IN&gl=IN&ceid=IN:en",
        publisher_url="https://news.google.com/",
        aggregator=True,
        badminton_only=True,
    ),
    FeedSource(
        id="gnews-bwf",
        name="Google News",
        url="https://news.google.com/rss/search?q=BWF+badminton+when:7d&hl=en&gl=US&ceid=US:en",
        publisher_url="https://news.google.com/",
        aggregator=True,
        badminton_only=True,
    ),
]
