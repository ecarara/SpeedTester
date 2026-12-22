# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright (C) 2026 Edson Angelo Carara

"""Download/upload chart rendering (matplotlib, headless Agg backend)."""

import io
from zoneinfo import ZoneInfo

import matplotlib

matplotlib.use("Agg")
import matplotlib.dates as mdates
import matplotlib.pyplot as plt
import pandas as pd


def build_chart(rows: list, timezone_name: str):
    if not rows:
        fig, ax = plt.subplots(figsize=(12, 5))
        ax.text(0.5, 0.5, "No data yet", ha="center", va="center", fontsize=14)
        ax.set_axis_off()
        return fig

    df = pd.DataFrame(rows)
    df["started_at"] = pd.to_datetime(df["started_at"], utc=True)
    df = df.sort_values("started_at").reset_index(drop=True)

    # Focus on the last 24h if there is more than a day of data.
    span_min = (df["started_at"].iloc[-1] - df["started_at"].iloc[0]).total_seconds() / 60
    if span_min > 24 * 60:
        cutoff = df["started_at"].iloc[-1] - pd.Timedelta(hours=24)
        df = df[df["started_at"] >= cutoff]

    fig, ax = plt.subplots(figsize=(14, 6))
    ax.plot(df["started_at"], df["download_mbps"], marker="o", label="Download", color="#1f77b4", linewidth=2)
    ax.plot(df["started_at"], df["upload_mbps"], marker="s", label="Upload", color="#ff7f0e", linewidth=2)
    ax.set_ylabel("Mbps")
    contracted = df["bandwidth_contracted_mbps"].dropna()
    if len(contracted):
        ax.axhline(
            float(contracted.iloc[-1]),
            color="#35c46b",
            linestyle="--",
            linewidth=1.8,
            label=f"Contrato ({float(contracted.iloc[-1]):g} Mbps)",
        )
    ax.set_xlabel(f"Hora ({timezone_name})")
    ax.set_title("SpeedTester — download/upload versus contrato")
    ax.legend()
    ax.grid(True, alpha=0.3)
    ax.xaxis.set_major_formatter(
        mdates.DateFormatter("%H:%M", tz=ZoneInfo(timezone_name))
    )
    fig.autofmt_xdate()
    return fig


def render_png(rows: list, timezone_name: str) -> bytes:
    fig = build_chart(rows, timezone_name)
    buf = io.BytesIO()
    fig.savefig(buf, format="png", dpi=110, bbox_inches="tight")
    plt.close(fig)
    buf.seek(0)
    return buf.read()
