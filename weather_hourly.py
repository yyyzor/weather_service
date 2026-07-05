#!/usr/bin/env python3
"""Fetch today's hourly weather forecast from the Open-Meteo API."""

from __future__ import annotations

import argparse
import json
from datetime import datetime
from typing import Any
from urllib.parse import urlencode
from urllib.request import urlopen
from zoneinfo import ZoneInfo


OPEN_METEO_FORECAST_URL = "https://api.open-meteo.com/v1/forecast"

WEATHER_CODE_KO = {
    0: "맑음",
    1: "대체로 맑음",
    2: "부분적으로 흐림",
    3: "흐림",
    45: "안개",
    48: "서리 안개",
    51: "약한 이슬비",
    53: "이슬비",
    55: "강한 이슬비",
    56: "약한 어는 이슬비",
    57: "강한 어는 이슬비",
    61: "약한 비",
    63: "비",
    65: "강한 비",
    66: "약한 어는 비",
    67: "강한 어는 비",
    71: "약한 눈",
    73: "눈",
    75: "강한 눈",
    77: "싸락눈",
    80: "약한 소나기",
    81: "소나기",
    82: "강한 소나기",
    85: "약한 눈 소나기",
    86: "강한 눈 소나기",
    95: "뇌우",
    96: "약한 우박 동반 뇌우",
    99: "강한 우박 동반 뇌우",
}


def build_url(latitude: float, longitude: float, timezone: str, date: str) -> str:
    params = {
        "latitude": latitude,
        "longitude": longitude,
        "timezone": timezone,
        "start_date": date,
        "end_date": date,
        "hourly": ",".join(
            [
                "temperature_2m",
                "relative_humidity_2m",
                "precipitation_probability",
                "precipitation",
                "weather_code",
                "wind_speed_10m",
            ]
        ),
    }
    return f"{OPEN_METEO_FORECAST_URL}?{urlencode(params)}"


def fetch_json(url: str) -> dict[str, Any]:
    with urlopen(url, timeout=10) as response:
        charset = response.headers.get_content_charset() or "utf-8"
        return json.loads(response.read().decode(charset))


def print_hourly_weather(data: dict[str, Any]) -> None:
    hourly = data["hourly"]
    units = data.get("hourly_units", {})

    print("오늘 1시간 간격 날씨")
    print(f"위치: 위도 {data['latitude']}, 경도 {data['longitude']}")
    print()

    for idx, time_text in enumerate(hourly["time"]):
        code = hourly["weather_code"][idx]
        weather = WEATHER_CODE_KO.get(code, f"날씨 코드 {code}")

        print(
            f"{time_text[-5:]} | "
            f"{weather} | "
            f"기온 {hourly['temperature_2m'][idx]}{units.get('temperature_2m', '')} | "
            f"습도 {hourly['relative_humidity_2m'][idx]}{units.get('relative_humidity_2m', '')} | "
            f"강수확률 {hourly['precipitation_probability'][idx]}{units.get('precipitation_probability', '')} | "
            f"강수량 {hourly['precipitation'][idx]}{units.get('precipitation', '')} | "
            f"풍속 {hourly['wind_speed_10m'][idx]}{units.get('wind_speed_10m', '')}"
        )


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Open-Meteo API로 오늘 날씨를 1시간 간격으로 가져옵니다."
    )
    parser.add_argument("--latitude", type=float, default=37.5665, help="위도")
    parser.add_argument("--longitude", type=float, default=126.9780, help="경도")
    parser.add_argument("--timezone", default="Asia/Seoul", help="예: Asia/Seoul")
    return parser.parse_args()


def main() -> None:
    args = parse_args()
    today = datetime.now(ZoneInfo(args.timezone)).date().isoformat()
    url = build_url(args.latitude, args.longitude, args.timezone, today)
    data = fetch_json(url)
    print_hourly_weather(data)


if __name__ == "__main__":
    main()
