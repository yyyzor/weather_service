from __future__ import annotations

import json
import sys
from datetime import datetime
from http import HTTPStatus
from http.server import BaseHTTPRequestHandler
from pathlib import Path
from typing import Any
from urllib.parse import parse_qs, urlencode, urlparse
from zoneinfo import ZoneInfo, ZoneInfoNotFoundError

ROOT_DIR = Path(__file__).resolve().parents[1]
if str(ROOT_DIR) not in sys.path:
    sys.path.insert(0, str(ROOT_DIR))

from plot_temperature import temperature_chart_base64
from weather_hourly import WEATHER_CODE_KO, build_url, fetch_json


GEOCODING_URL = "https://geocoding-api.open-meteo.com/v1/search"

LOCATION_ALIASES = {
    "서울": "Seoul",
    "부산": "Busan",
    "인천": "Incheon",
    "대구": "Daegu",
    "대전": "Daejeon",
    "광주": "Gwangju",
    "울산": "Ulsan",
    "제주": "Jeju",
    "수원": "Suwon",
    "성남": "Seongnam",
    "고양": "Goyang",
    "용인": "Yongin",
    "청주": "Cheongju",
    "전주": "Jeonju",
    "춘천": "Chuncheon",
    "강릉": "Gangneung",
}


def geocode_location(location: str) -> dict[str, Any]:
    query = LOCATION_ALIASES.get(location.strip(), location.strip())
    params = {
        "name": query,
        "count": 1,
        "language": "ko",
        "format": "json",
    }
    data = fetch_json(f"{GEOCODING_URL}?{urlencode(params)}")
    results = data.get("results") or []

    if not results:
        raise ValueError(f"'{location}' 위치를 찾지 못했습니다.")

    return results[0]


def today_for_timezone(timezone: str) -> str:
    try:
        return datetime.now(ZoneInfo(timezone)).date().isoformat()
    except ZoneInfoNotFoundError:
        return datetime.now().date().isoformat()


def latest_weather_summary(data: dict[str, Any]) -> dict[str, Any]:
    hourly = data["hourly"]
    timezone = data.get("timezone") or "UTC"
    try:
        now_hour = datetime.now(ZoneInfo(timezone)).hour
    except ZoneInfoNotFoundError:
        now_hour = datetime.now().hour

    idx = min(now_hour, len(hourly["time"]) - 1)
    code = hourly["weather_code"][idx]
    return {
        "time": hourly["time"][idx][-5:],
        "weather": WEATHER_CODE_KO.get(code, f"날씨 코드 {code}"),
        "temperature": hourly["temperature_2m"][idx],
        "humidity": hourly["relative_humidity_2m"][idx],
        "rainProbability": hourly["precipitation_probability"][idx],
        "precipitation": hourly["precipitation"][idx],
        "wind": hourly["wind_speed_10m"][idx],
    }


def fetch_weather_response(location: str) -> dict[str, Any]:
    place = geocode_location(location)
    timezone = place.get("timezone") or "UTC"
    today = today_for_timezone(timezone)
    url = build_url(place["latitude"], place["longitude"], timezone, today)
    forecast = fetch_json(url)
    place_name = ", ".join(
        part
        for part in [place.get("name"), place.get("admin1"), place.get("country")]
        if part
    )

    return {
        "place": {
            "name": place_name,
            "latitude": place.get("latitude"),
            "longitude": place.get("longitude"),
            "timezone": timezone,
        },
        "units": forecast.get("hourly_units", {}),
        "summary": latest_weather_summary(forecast),
        "chart": temperature_chart_base64(forecast),
    }


class handler(BaseHTTPRequestHandler):
    def do_GET(self) -> None:
        query = parse_qs(urlparse(self.path).query)
        location = (query.get("location") or [""])[0].strip()

        if not location:
            self.write_json(
                {"error": "location 파라미터가 필요합니다."},
                status=HTTPStatus.BAD_REQUEST,
            )
            return

        try:
            payload = fetch_weather_response(location)
            self.write_json(payload)
        except Exception as exc:
            self.write_json({"error": str(exc)}, status=HTTPStatus.BAD_REQUEST)

    def write_json(self, payload: dict[str, Any], status: HTTPStatus = HTTPStatus.OK) -> None:
        body = json.dumps(payload, ensure_ascii=False).encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Cache-Control", "s-maxage=300, stale-while-revalidate=600")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)
