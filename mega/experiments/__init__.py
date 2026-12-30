"""Standalone analytics experiments for owner review."""

from pathlib import Path

ASSET_DIR = Path(__file__).with_name("assets")


def forecast_week(context):
    """First display week for forecasts, without changing official results."""
    # New Year issue: preview the next slate while Titans–49ers is still open.
    if context.snapshot_id == "98174b9f3f29e383":
        return context.export_week_index + 2
    return context.next_scheduled_week
