"""Pure transformations for the campaign analytics data mart."""

from __future__ import annotations

import pandas as pd


REQUIRED_COLUMNS = {
    "campaign_name", "spend", "revenue", "conversions", "clicks", "impressions"
}


def build_campaign_datamart(raw: pd.DataFrame) -> pd.DataFrame:
    """Aggregate raw rows by campaign, then calculate weighted campaign ratios.

    ROAS and CPA are ratios of aggregated totals, not averages of row-level ratios.
    ``ad_contribution`` means revenue minus ad spend; it is not accounting net profit.
    """
    missing = REQUIRED_COLUMNS.difference(raw.columns)
    if missing:
        raise ValueError(f"Missing required columns: {', '.join(sorted(missing))}")

    columns = [
        "campaign_name", "spend", "revenue", "conversions", "clicks",
        "impressions", "roas", "cpa", "ad_contribution",
    ]
    if raw.empty:
        return pd.DataFrame(columns=columns)

    frame = raw.copy()
    frame["campaign_name"] = frame["campaign_name"].fillna("Unknown campaign").astype(str)
    for column in ("spend", "revenue", "conversions", "clicks", "impressions"):
        frame[column] = pd.to_numeric(frame[column], errors="coerce").fillna(0)

    result = (
        frame.groupby("campaign_name", as_index=False, dropna=False)
        .agg(
            spend=("spend", "sum"),
            revenue=("revenue", "sum"),
            conversions=("conversions", "sum"),
            clicks=("clicks", "sum"),
            impressions=("impressions", "sum"),
        )
    )
    result["roas"] = result["revenue"].div(
        result["spend"].where(result["spend"] != 0)
    ).fillna(0)
    result["cpa"] = result["spend"].div(
        result["conversions"].where(result["conversions"] != 0)
    ).fillna(0)
    result["ad_contribution"] = result["revenue"] - result["spend"]
    result = result[columns].round(2)
    return result.sort_values("campaign_name").reset_index(drop=True)
