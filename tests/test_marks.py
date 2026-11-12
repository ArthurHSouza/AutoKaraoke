import pytest

from onemoresong.lyrics import marks


@pytest.mark.parametrize("text, expected", [
    ("83.5", 83.5), ("83,5", 83.5), ("1:23.5", 83.5), (" 0:05 ", 5.0), ("12", 12.0),
    (12, 12.0), (7.25, 7.25), ("", None), (None, None), (float("nan"), None),
])
def test_parse_time(text, expected):
    assert marks.parse_time(text) == expected


@pytest.mark.parametrize("text", ["abc", "1:2:3", "-5", "1.2.3"])
def test_parse_time_invalid(text):
    with pytest.raises(ValueError, match="Tempo inválido"):
        marks.parse_time(text)


def test_format_time():
    assert marks.format_time(83.5) == "1:23.50"
    assert marks.format_time(5) == "0:05.00"
    assert marks.parse_time(marks.format_time(112.32)) == pytest.approx(112.32)


def test_marks_from_rows_reads_the_interface_table():
    rows = [[1, "0:20.00", "", "a"], [2, "", "", "b"], [3, "1:29.00", "1:35.50", "c"], [4, "1:52.00", "", "d"]]
    assert marks.marks_from_rows(rows) == ({0: 20.0, 2: 89.0, 3: 112.0}, {2: 95.5})


def test_marks_from_rows_accepts_user_edits():
    rows = [[1, "20", "", "a"], [2, "", None, "b"], [3, "1:29", "1:31,5", "c"], [4, None, "", "d"]]
    assert marks.marks_from_rows(rows) == ({0: 20.0, 2: 89.0}, {2: 91.5})


def test_marks_from_rows_accepts_old_three_column_rows():
    assert marks.marks_from_rows([[1, "20", "a"], [2, "", "b"]]) == ({0: 20.0}, {})


@pytest.mark.parametrize("rows, message", [
    ([[1, "0:50", "", "a"], [2, "0:40", "", "b"]], "em ordem"),
    ([[1, "", "0:50", "a"]], "tem fim, mas não tem início"),
    ([[1, "0:50", "0:49", "a"]], "depois do início"),
    ([[1, "0:10", "0:21", "a"], [2, "0:20", "", "b"]], "passa do início da linha 2"),
])
def test_marks_from_rows_rejects_invalid(rows, message):
    with pytest.raises(ValueError, match=message):
        marks.marks_from_rows(rows)
