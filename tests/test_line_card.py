import html
import re

from engine import cards


def test_line_card_fits_long_lines_and_escapes_them():
    for line in ("Stay in.", "W" * 12 + " " + "W" * 12 + " <b>&", "You give the advice you once needed. It’s very good, honestly."):
        svg = cards.line_card("Monday 04 January", line, "mars is pulling against your Venus")
        assert "<b>" not in svg and "Mars is pulling" in svg and "mysignapp.com" in svg
        assert "font/woff2;base64," in svg                 # an image can't fetch a font
        rows = re.findall(r'font-size="(\d+)" font-weight="800"[^>]*>([^<]*)<', svg)
        assert rows and all(int(s) * .54 * len(html.unescape(t)) <= 890 for s, t in rows)
