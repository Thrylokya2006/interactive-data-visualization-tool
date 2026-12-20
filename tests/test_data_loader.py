import pytest

from data_visualizer.data_loader import DatasetError, load_csv


def test_utf8_bom_and_quoted_fields(tmp_path):
    path = tmp_path / "data.csv"
    path.write_text(' Name ,Value\n"North, East",12\nSouth,\n', encoding="utf-8-sig")
    frame = load_csv(path)
    assert list(frame.columns) == ["Name", "Value"]
    assert frame.iloc[0, 0] == "North, East"
    assert frame["Value"].isna().sum() == 1


@pytest.mark.parametrize("content", [
    "", "A,B\n", "A,A\n1,2\n", "A,\n1,2\n",
    "A,B\n1,2\n3\n", 'A,B\n"unterminated,2\n',
])
def test_invalid_csv(tmp_path, content):
    path = tmp_path / "bad.csv"
    path.write_text(content, encoding="utf-8")
    with pytest.raises(DatasetError):
        load_csv(path)


def test_explicit_encoding_and_missing_file(tmp_path):
    path = tmp_path / "legacy.csv"
    path.write_bytes("Name,Value\nCafé,2\n".encode("cp1252"))
    with pytest.raises(DatasetError, match="decode"):
        load_csv(path)
    assert load_csv(path, "cp1252").iloc[0, 0] == "Café"
    with pytest.raises(DatasetError, match="Cannot load"):
        load_csv(tmp_path / "missing.csv")
