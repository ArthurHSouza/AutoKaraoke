import json

import pytest

from onemoresong import sync_ui


@pytest.mark.parametrize("text, expected", [
    ("83.5", 83.5), ("83,5", 83.5), ("1:23.5", 83.5), (" 0:05 ", 5.0), ("12", 12.0),
    (12, 12.0), (7.25, 7.25), ("", None), (None, None), (float("nan"), None),
])
def test_parse_time(text, expected):
    assert sync_ui.parse_time(text) == expected


@pytest.mark.parametrize("text", ["abc", "1:2:3", "-5", "1.2.3"])
def test_parse_time_invalid(text):
    with pytest.raises(ValueError, match="Tempo inválido"):
        sync_ui.parse_time(text)


def test_format_time():
    assert sync_ui.format_time(83.5) == "1:23.50"
    assert sync_ui.format_time(5) == "0:05.00"
    assert sync_ui.parse_time(sync_ui.format_time(112.32)) == pytest.approx(112.32)


def test_rows_from_marks_accepts_js_string_keys():
    lines = ["Once upon a time I knew", "What the point was", "Maybe you did too"]
    rows = sync_ui.rows_from_marks(lines, {"0": 20.0, "2": 31.5}, {"0": 23.25})
    assert rows == [[1, "0:20.00", "0:23.25", lines[0]], [2, "", "", lines[1]], [3, "0:31.50", "", lines[2]]]


def test_marks_from_rows_roundtrip():
    rows = sync_ui.rows_from_marks(["a", "b", "c", "d"], {"0": 20.0, "2": 89.0, "3": 112.0}, {"2": 95.5})
    assert sync_ui.marks_from_rows(rows) == ({0: 20.0, 2: 89.0, 3: 112.0}, {2: 95.5})


def test_marks_from_rows_accepts_user_edits():
    rows = [[1, "20", "", "a"], [2, "", None, "b"], [3, "1:29", "1:31,5", "c"], [4, None, "", "d"]]
    assert sync_ui.marks_from_rows(rows) == ({0: 20.0, 2: 89.0}, {2: 91.5})


def test_marks_from_rows_accepts_old_three_column_rows():
    assert sync_ui.marks_from_rows([[1, "20", "a"], [2, "", "b"]]) == ({0: 20.0}, {})


@pytest.mark.parametrize("rows, message", [
    ([[1, "0:50", "", "a"], [2, "0:40", "", "b"]], "em ordem"),
    ([[1, "", "0:50", "a"]], "tem fim, mas não tem início"),
    ([[1, "0:50", "0:49", "a"]], "depois do início"),
    ([[1, "0:10", "0:21", "a"], [2, "0:20", "", "b"]], "passa do início da linha 2"),
])
def test_marks_from_rows_rejects_invalid(rows, message):
    with pytest.raises(ValueError, match=message):
        sync_ui.marks_from_rows(rows)


def test_player_value_and_audio_url():
    value = json.loads(sync_ui.player_value("/tmp/gradio/abc/Minha Música.mp3", ["x"]))
    assert value == {"audio": "/gradio_api/file=/tmp/gradio/abc/Minha%20M%C3%BAsica.mp3", "lines": ["x"]}


def test_templates_have_no_python_template_markers():
    # html/css_template são template strings do JS: "${" ali seria interpretado pelo Gradio.
    assert "${" not in sync_ui.HTML_TEMPLATE and "${" not in sync_ui.CSS_TEMPLATE
    assert "trigger('input'" in sync_ui.JS_ON_LOAD and "watch('value'" in sync_ui.JS_ON_LOAD
