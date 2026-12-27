from datetime import date

from mercadona_tracker.gmail_fetcher import imap_date


def test_imap_date_is_locale_independent():
    assert imap_date(date(2024, 1, 5)) == "05-Jan-2024"
    assert imap_date(date(2026, 12, 31)) == "31-Dec-2026"
