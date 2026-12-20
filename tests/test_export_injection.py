import csv
from datetime import UTC, datetime

import pytest
from pydantic import HttpUrl

from lipsa.exporters.csv import CSVExporter
from lipsa.exporters.excel import ExcelExporter
from lipsa.models.post import Post


def make_post(text: str, author_name: str = "Safe Name") -> Post:
    return Post(
        post_urn="test:post:1",
        url=HttpUrl("https://www.linkedin.com/posts/example"),
        text=text,
        author_name=author_name,
        author_profile_url=HttpUrl("https://www.linkedin.com/in/example"),
        posted_at=datetime(2026, 1, 1, tzinfo=UTC),
    )


@pytest.mark.parametrize("formula", ["=1+1", "+1+1", "-1+1", "@SUM(A1:A2)", " \t=1+1"])
def test_csv_export_prefixes_formula_like_text(tmp_path, formula):
    output = tmp_path / "posts.csv"
    CSVExporter().export([make_post(formula, author_name=formula)], output)

    with output.open(newline="", encoding="utf-8") as file:
        row = next(csv.DictReader(file))

    assert row["text"] == "'" + formula
    assert row["author_name"] == "'" + formula


def test_excel_export_stores_formula_like_text_as_plain_text(tmp_path):
    openpyxl = pytest.importorskip("openpyxl")
    output = tmp_path / "posts.xlsx"
    formula = '=HYPERLINK("https://example.invalid","click")'

    ExcelExporter().export(
        [make_post(formula, author_name=formula)],
        output,
        job_metadata={"purpose": formula},
    )
    worksheet = openpyxl.load_workbook(output, data_only=False).active

    # Metadata occupies rows 1-3; the table header is row 4 and data row is row 5.
    assert worksheet["B2"].value == formula
    assert worksheet["B2"].data_type == "s"
    assert worksheet["C5"].value == formula
    assert worksheet["C5"].data_type == "s"
    assert worksheet["D5"].value == formula
    assert worksheet["D5"].data_type == "s"
