import pandas as pd

from mbauto.application.summary import compute_summary


def test_summary_totals_synthetic_catalog_workbook(tmp_path) -> None:
    workbook = tmp_path / "synthetic_summary.xlsx"
    pd.DataFrame(
        [
            {"Артикул": "DEMO-01", "Количество": 2, "Цена": 1200.0},
            {"Артикул": "DEMO-02", "Количество": 1, "Цена": 899.5},
        ]
    ).to_excel(workbook, index=False, engine="xlsxwriter")

    summary = compute_summary(workbook)

    assert summary["total_qty"] == 3
    assert summary["total_price"] == 3299.5
    assert summary["elapsed"] >= 0
