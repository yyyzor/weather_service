#!/usr/bin/env python3
"""Save a Matplotlib chart of today's hourly temperature from Open-Meteo."""

from __future__ import annotations

import argparse
import base64
from io import BytesIO
import os
import tempfile
from datetime import datetime
from zoneinfo import ZoneInfo

os.environ.setdefault("MPLCONFIGDIR", os.path.join(tempfile.gettempdir(), "matplotlib"))

import matplotlib

matplotlib.use("Agg")

import matplotlib.dates as mdates
import matplotlib.pyplot as plt

from weather_hourly import build_url, fetch_json


def build_temperature_figure(data: dict):
    hourly = data["hourly"]
    units = data.get("hourly_units", {})
    times = [datetime.fromisoformat(time_text) for time_text in hourly["time"]]
    temperatures = hourly["temperature_2m"]
    temperature_unit = units.get("temperature_2m", "C")

    fig, ax = plt.subplots(figsize=(12, 6), dpi=150)
    ax.plot(
        times,
        temperatures,
        color="#d94f30",
        linewidth=2.4,
        marker="o",
        markersize=4,
    )
    ax.fill_between(times, temperatures, min(temperatures) - 1, color="#d94f30", alpha=0.12)

    ax.set_title("Today's Hourly Temperature", fontsize=16, pad=14)
    ax.set_xlabel("Time")
    ax.set_ylabel(f"Temperature ({temperature_unit})")
    ax.grid(True, axis="y", alpha=0.3)
    ax.spines["top"].set_visible(False)
    ax.spines["right"].set_visible(False)
    ax.xaxis.set_major_formatter(mdates.DateFormatter("%H:%M"))
    ax.xaxis.set_major_locator(mdates.HourLocator(interval=2))
    fig.autofmt_xdate(rotation=45)
    fig.tight_layout()
    return fig


def plot_temperature(data: dict, output: str) -> None:
    fig = build_temperature_figure(data)
    fig.savefig(output)
    plt.close(fig)


def temperature_chart_base64(data: dict) -> str:
    fig = build_temperature_figure(data)
    buffer = BytesIO()
    fig.savefig(buffer, format="png")
    plt.close(fig)
    return base64.b64encode(buffer.getvalue()).decode("ascii")


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Open-Meteo API로 오늘 시간별 기온을 가져와 그래프로 저장합니다."
    )
    parser.add_argument("--latitude", type=float, default=37.5665, help="위도")
    parser.add_argument("--longitude", type=float, default=126.9780, help="경도")
    parser.add_argument("--timezone", default="Asia/Seoul", help="예: Asia/Seoul")
    parser.add_argument("--output", default="temperature_today.png", help="저장할 그래프 파일명")
    return parser.parse_args()


def main() -> None:
    args = parse_args()
    today = datetime.now(ZoneInfo(args.timezone)).date().isoformat()
    url = build_url(args.latitude, args.longitude, args.timezone, today)
    data = fetch_json(url)
    plot_temperature(data, args.output)
    print(f"그래프 저장 완료: {args.output}")


if __name__ == "__main__":
    main()
