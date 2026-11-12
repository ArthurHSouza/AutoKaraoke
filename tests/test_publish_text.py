"""Textos do YouTube (onemoresong/publish/text.py): título, descrição bilíngue, hashtags e tags."""
from onemoresong.publish.text import build_description, build_tags, build_title, hashtag, title_error


def test_title():
    assert build_title("Blood", "Starbenders") == "Blood - Starbenders (Karaoke)"
    assert title_error("x" * 101)
    assert title_error("a <b>")
    assert title_error("Blood - Starbenders (Karaoke)") is None


def test_hashtag_keeps_only_letters_and_digits():
    assert hashtag("Time Stops") == "TimeStops"
    assert hashtag("time stops") == "TimeStops"
    assert hashtag("AC/DC") == "ACDC"
    assert hashtag("Ação & Reação") == "AcaoReacao"
    assert hashtag("🔥!!") == ""


def test_description_has_both_languages():
    d = build_description("Blood", "Starbenders")
    assert d.startswith("One More Song - Karaoke\n\nPrepare a voz")
    assert "originalmente interpretada por Starbenders" in d
    assert "originally performed by Starbenders" in d
    assert "Música: Blood\nArtista original: Starbenders" in d
    assert "Song: Blood\nOriginal Artist: Starbenders" in d
    assert "\n" + "-" * 40 + "\n" in d
    assert d.count("One More Song - Karaoke") == 2
    assert d.rstrip().endswith("#Karaoke #OneMoreSong #Starbenders #Blood #KaraokeVersion #SingAlong")


def test_description_drops_empty_hashtag():
    d = build_description("🔥", "Starbenders")
    last = d.rstrip().splitlines()[-1]
    assert last == "#Karaoke #OneMoreSong #Starbenders #KaraokeVersion #SingAlong"


def test_tags():
    tags = build_tags("Blood", "Starbenders")
    assert tags == ["blood karaoke", "starbenders karaoke", "blood starbenders karaoke", "blood instrumental",
                    "blood letra", "blood lyrics", "karaoke", "one more song"]
    long = build_tags("x" * 120, "y" * 120)
    assert sum(len(t) for t in long) <= 500 and long[0] == "x" * 120 + " karaoke"
