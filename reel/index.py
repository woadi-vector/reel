"""
Provenance index queries.

Genblaze's ParquetSink writes run/step/asset tables locally alongside the B2
uploads. This module turns that into the app's signature feature: ask the
manifest index questions instead of scraping the bucket.

This is the "meaningful B2 + provenance" story for judging — durable assets in
B2, queryable lineage in Parquet, both emitted in one sink operation.
"""

from __future__ import annotations

from pathlib import Path

import pandas as pd

from . import config


def _load(table: str) -> pd.DataFrame:
    """Load a Parquet table written by ParquetSink. Table names depend on the
    genblaze schema (typically runs / steps / assets) — adjust if the installed
    version names them differently."""
    path = Path(config.PARQUET_DIR) / f"{table}.parquet"
    if not path.exists():
        # ParquetSink may write partitioned dirs rather than single files.
        dir_path = Path(config.PARQUET_DIR) / table
        if dir_path.is_dir():
            return pd.read_parquet(dir_path)
        raise FileNotFoundError(
            f"No Parquet for '{table}' at {path}. Run a pipeline first, or check "
            f"the genblaze ParquetSink schema/table names for your version."
        )
    return pd.read_parquet(path)


def shots_for_draft(draft: str = config.DRAFT) -> pd.DataFrame:
    """Every asset generated under a given draft, with model + cost."""
    assets = _load("assets")
    runs = _load("runs")
    df = assets.merge(runs, on="run_id", suffixes=("", "_run"))
    if "draft" in df.columns:
        df = df[df["draft"] == draft]
    cols = [c for c in ["run_id", "model", "modality", "cost_usd", "sha256", "url"] if c in df.columns]
    return df[cols]


def cost_summary() -> pd.DataFrame:
    """Total spend grouped by model — the CFO view."""
    steps = _load("steps")
    if "cost_usd" not in steps.columns:
        return pd.DataFrame()
    return (
        steps.groupby("model", dropna=False)["cost_usd"]
        .agg(["count", "sum"])
        .rename(columns={"count": "generations", "sum": "total_usd"})
        .reset_index()
        .sort_values("total_usd", ascending=False)
    )
