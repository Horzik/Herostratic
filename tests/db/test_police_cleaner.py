"""
test_article_cleaner.py

Tests against real data patterns observed in the police scraper output.
"""

from db.tools.police_art_cleaner import (
    clean_text,
    strip_boilerplate,
    clean_author,
    clean_title,
    clean_content,
    clean_description,
    clean_article_fields,
    clean_location_fields,
    enforce_length,
    normalize_unicode,
    collapse_whitespace,
)


# TODO make into pytest

def test_clean_text_basic():
    assert clean_text("  hello   world  ") == "hello world"
    assert clean_text(None) is None
    assert clean_text("") is None
    assert clean_text("   ") is None


def test_clean_text_xa0():
    """Non-breaking spaces (\xa0) should become regular spaces."""
    assert clean_text("hello\xa0world") == "hello world"
    assert clean_text("vytisknout\xa0") == "vytisknout"


def test_clean_text_mixed_whitespace():
    text = "line one\n\n  line two\t\ttabbed\r\nwindows"
    assert clean_text(text) == "line one line two tabbed windows"


def test_normalize_unicode():
    # NFKC converts \xa0 to regular space
    assert normalize_unicode("\xa0") == " "
    # Fullwidth chars
    assert normalize_unicode("Ａ") == "A"


def test_collapse_whitespace():
    assert collapse_whitespace("a  b   c") == "a b c"
    assert collapse_whitespace("a\n\nb\tc") == "a b c"


def test_strip_boilerplate():
    """Remove social/print link labels that leak through get_text()."""
    # Basic boilerplate removal
    assert strip_boilerplate("article text vytisknout ").strip() == "article text"
    assert strip_boilerplate("text e-mailem ").strip() == "text"
    assert strip_boilerplate("text X Corp. ").strip() == "text"
    assert strip_boilerplate("text Facebook ").strip() == "text"

    # All together (as they appear in real data)
    dirty = "actual content vytisknout  e-mailem  X Corp.  Facebook "
    cleaned = strip_boilerplate(dirty).strip()
    result = " ".join(cleaned.split())  # collapse leftover spaces
    assert result == "actual content"


def test_clean_author_simple():
    assert clean_author("por. Bc. Jan Novák") == "por. Bc. Jan Novák"


def test_clean_author_with_trailing_metadata():
    """Real pattern: author field includes org + date after pipe or newline."""
    raw = "por. Bc. Richard Palát\nSTP Ostrava | 25. 5. 2017"
    assert clean_author(raw) == "por. Bc. Richard Palát"


def test_clean_author_with_boilerplate():
    """Real pattern: the worst case — author field has everything."""
    raw = "por. Bc. Richard Palát\nSTP Ostrava | 25. 5. 2017\n\nvytisknout\xa0\n\ne-mailem\xa0\n\n\n          X Corp.\n          \xa0\n\n\n          Facebook\n"
    result = clean_author(raw)
    assert result == "por. Bc. Richard Palát"


def test_clean_author_with_email():
    raw = "por. Bc. Hana Kotková, tiskpe@mvcr.cz"
    result = clean_author(raw)
    # Should strip the email but keep the name
    assert "Hana Kotková" in result
    assert "@" not in result


def test_clean_author_none_empty():
    assert clean_author(None) is None
    assert clean_author("") is None
    assert clean_author("   ") is None
    assert clean_author("X") is None  # too short after cleaning


def test_clean_title_basic():
    assert clean_title("  Vandal řádil na hradě  ") == "Vandal řádil na hradě"


def test_clean_title_with_boilerplate():
    raw = "Vandal řádil na hradě vytisknout  e-mailem "
    result = clean_title(raw)
    assert result == "Vandal řádil na hradě"


def test_clean_content_real_pattern():
    """Content with trailing boilerplate (social links)."""
    raw = (
        "Neznámý vandal poškodil kovovou mříž, která vedla do volných prostor hradu. "
        "Zde na provozním objektu vylomil ze zárubní dveře a vnikl do vnitřních prostor.\n"
        "por. Bc. Hana Kotková, tiskpe@mvcr.cz\n6. října 2010\n"
        "vytisknout\xa0\ne-mailem\xa0\n\n          X Corp.\n          \xa0\n\n          Facebook\n"
    )
    result = clean_content(raw)
    assert "Neznámý vandal" in result
    assert "vytisknout" not in result
    assert "Facebook" not in result
    assert "X Corp." not in result
    assert "\xa0" not in result


def test_clean_content_none():
    assert clean_content(None) is None
    assert clean_content("") is None


def test_clean_description():
    raw = "PELHŘIMOVSKO: Terčem se stalo měděné oplechování.\xa0"
    result = clean_description(raw)
    assert result == "PELHŘIMOVSKO: Terčem se stalo měděné oplechování."


def test_enforce_length_warns(capfd):
    """Long fields get truncated with a warning."""
    long_title = "A" * 600
    result = enforce_length(long_title, 'title', 'http://example.com')
    assert len(result) == 500


def test_enforce_length_ok():
    normal = "Short title"
    result = enforce_length(normal, 'title')
    assert result == normal


def test_clean_article_fields_integration():
    """Full integration test with a realistic raw result dict."""
    raw = {
        "source": "policie",
        "url": "https://policie.gov.cz/clanek/vandal-radil-na-hrade.aspx",
        "year": 2010,
        "date": "2010-10-06",
        "author": "por. Bc. Hana Kotková\nSTP Ostrava | 6. 10. 2010\nvytisknout\xa0\ne-mailem\xa0\nX Corp.\xa0\nFacebook\n",
        "title": "  Vandal řádil na hradě  ",
        "description": "PELHŘIMOVSKO: Terčem se stalo měděné oplechování.\xa0",
        "content": (
            "Neznámý vandal poškodil kovovou mříž. "
            "Škoda poškozením vznikla ve výši patnáct tisíc korun.\n"
            "por. Bc. Hana Kotková, tiskpe@mvcr.cz\n6. října 2010\n"
            "vytisknout\xa0\ne-mailem\xa0\nX Corp.\xa0\nFacebook\n"
        ),
        "region": "Kraj Vysočina",
        "district": "Pelhřimov ",
        "municipality": " Pelhřimov",
    }

    cleaned = clean_article_fields(raw)

    assert cleaned["source"] == "policie"
    assert cleaned["url"] == "https://policie.gov.cz/clanek/vandal-radil-na-hrade.aspx"
    assert cleaned["year"] == 2010
    assert cleaned["date"] == "2010-10-06"  # passed through, parse_date_fix handles separately
    assert cleaned["author"] == "por. Bc. Hana Kotková"
    assert cleaned["title"] == "Vandal řádil na hradě"
    assert "vytisknout" not in cleaned["description"]
    assert "\xa0" not in cleaned["description"]
    assert "vytisknout" not in cleaned["content"]
    assert "Facebook" not in cleaned["content"]
    assert "X Corp." not in cleaned["content"]
    assert "Neznámý vandal" in cleaned["content"]


def test_clean_location_fields():
    raw = {
        "region": "  Kraj Vysočina\xa0",
        "district": "Pelhřimov ",
        "municipality": None,
    }
    cleaned = clean_location_fields(raw)
    assert cleaned["region"] == "Kraj Vysočina"
    assert cleaned["district"] == "Pelhřimov"
    assert cleaned["municipality"] is None


if __name__ == "__main__":
    # Run all tests manually if pytest isn't available
    import sys

    test_functions = [v for k, v in globals().items() if k.startswith("test_") and callable(v)]
    passed = 0
    failed = 0

    for test_fn in test_functions:
        try:
            # Skip tests that need pytest fixtures (capfd)
            import inspect
            params = inspect.signature(test_fn).parameters
            if params:
                print(f"  SKIP {test_fn.__name__} (needs pytest fixture)")
                continue

            test_fn()
            print(f"  PASS {test_fn.__name__}")
            passed += 1
        except Exception as e:
            print(f"  FAIL {test_fn.__name__}: {e}")
            failed += 1

    print(f"\n{passed} passed, {failed} failed")
    sys.exit(1 if failed else 0)
