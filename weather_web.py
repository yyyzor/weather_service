#!/usr/bin/env python3
"""Small weather search web page powered by Open-Meteo and Matplotlib."""

from __future__ import annotations

import argparse
import html
from datetime import datetime
from http import HTTPStatus
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from typing import Any
from urllib.parse import parse_qs, urlencode, urlparse
from zoneinfo import ZoneInfo, ZoneInfoNotFoundError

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


def fetch_weather_for_location(location: str) -> dict[str, Any]:
    place = geocode_location(location)
    timezone = place.get("timezone") or "UTC"
    today = today_for_timezone(timezone)
    url = build_url(place["latitude"], place["longitude"], timezone, today)
    forecast = fetch_json(url)
    return {
        "place": place,
        "forecast": forecast,
        "chart": temperature_chart_base64(forecast),
    }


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
        "rain_probability": hourly["precipitation_probability"][idx],
        "precipitation": hourly["precipitation"][idx],
        "wind": hourly["wind_speed_10m"][idx],
    }


def render_page(location: str = "", result: dict[str, Any] | None = None, error: str = "") -> str:
    safe_location = html.escape(location)
    result_html = ""

    if result:
        place = result["place"]
        forecast = result["forecast"]
        units = forecast.get("hourly_units", {})
        summary = latest_weather_summary(forecast)
        place_name = ", ".join(
            part
            for part in [
                place.get("name"),
                place.get("admin1"),
                place.get("country"),
            ]
            if part
        )

        result_html = f"""
        <section class="weather-result">
          <div class="result-header">
            <div>
              <p class="eyebrow">검색 결과</p>
              <h2>{html.escape(place_name)}</h2>
            </div>
            <div class="temperature-now">
              <span>{summary["temperature"]}</span>
              <small>{html.escape(units.get("temperature_2m", "C"))}</small>
            </div>
          </div>

          <div class="summary-grid">
            <div><strong>{summary["time"]}</strong><span>기준 시간</span></div>
            <div><strong>{html.escape(summary["weather"])}</strong><span>현재 날씨</span></div>
            <div><strong>{summary["humidity"]}{html.escape(units.get("relative_humidity_2m", "%"))}</strong><span>습도</span></div>
            <div><strong>{summary["rain_probability"]}{html.escape(units.get("precipitation_probability", "%"))}</strong><span>강수확률</span></div>
            <div><strong>{summary["precipitation"]}{html.escape(units.get("precipitation", "mm"))}</strong><span>강수량</span></div>
            <div><strong>{summary["wind"]}{html.escape(units.get("wind_speed_10m", "km/h"))}</strong><span>풍속</span></div>
          </div>

          <div class="chart-wrap">
            <img src="data:image/png;base64,{result["chart"]}" alt="오늘 시간별 기온 그래프" />
          </div>
        </section>
        """

    error_html = f'<p class="error">{html.escape(error)}</p>' if error else ""

    return f"""<!doctype html>
<html lang="ko">
<head>
  <meta charset="utf-8" />
  <meta name="viewport" content="width=device-width, initial-scale=1" />
  <title>오늘 날씨 검색</title>
  <style>
    :root {{
      color-scheme: light;
      --bg: #f6f7f9;
      --surface: #ffffff;
      --ink: #20242c;
      --muted: #667085;
      --line: #d9dde5;
      --accent: #d94f30;
      --accent-dark: #ad351c;
      --focus: #1f7a8c;
    }}

    * {{
      box-sizing: border-box;
    }}

    body {{
      margin: 0;
      min-height: 100vh;
      background: var(--bg);
      color: var(--ink);
      font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", sans-serif;
    }}

    main {{
      width: min(1080px, calc(100% - 32px));
      margin: 0 auto;
      padding: 44px 0;
    }}

    .search-panel {{
      background: var(--surface);
      border: 1px solid var(--line);
      border-radius: 8px;
      padding: 28px;
      box-shadow: 0 16px 40px rgba(15, 23, 42, 0.08);
    }}

    h1 {{
      margin: 0 0 8px;
      font-size: clamp(28px, 4vw, 44px);
      line-height: 1.1;
      letter-spacing: 0;
    }}

    .lead {{
      margin: 0 0 24px;
      color: var(--muted);
      font-size: 16px;
      line-height: 1.55;
    }}

    form {{
      display: flex;
      gap: 10px;
      align-items: center;
    }}

    label {{
      position: absolute;
      width: 1px;
      height: 1px;
      overflow: hidden;
      clip: rect(0 0 0 0);
    }}

    input {{
      width: 100%;
      height: 48px;
      border: 1px solid var(--line);
      border-radius: 8px;
      padding: 0 14px;
      color: var(--ink);
      font-size: 16px;
      outline: none;
    }}

    input:focus {{
      border-color: var(--focus);
      box-shadow: 0 0 0 3px rgba(31, 122, 140, 0.16);
    }}

    button {{
      height: 48px;
      border: 0;
      border-radius: 8px;
      padding: 0 22px;
      background: var(--accent);
      color: white;
      font-size: 16px;
      font-weight: 700;
      white-space: nowrap;
      cursor: pointer;
    }}

    button:hover {{
      background: var(--accent-dark);
    }}

    .error {{
      margin: 16px 0 0;
      color: #b42318;
      font-weight: 700;
    }}

    .weather-result {{
      margin-top: 22px;
      background: var(--surface);
      border: 1px solid var(--line);
      border-radius: 8px;
      padding: 24px;
    }}

    .result-header {{
      display: flex;
      justify-content: space-between;
      gap: 18px;
      align-items: flex-start;
      margin-bottom: 18px;
    }}

    .eyebrow {{
      margin: 0 0 6px;
      color: var(--accent);
      font-size: 13px;
      font-weight: 800;
    }}

    h2 {{
      margin: 0;
      font-size: clamp(22px, 3vw, 32px);
      letter-spacing: 0;
    }}

    .temperature-now {{
      display: flex;
      align-items: baseline;
      gap: 4px;
      color: var(--accent);
      font-weight: 800;
    }}

    .temperature-now span {{
      font-size: clamp(34px, 5vw, 56px);
      line-height: 1;
    }}

    .temperature-now small {{
      font-size: 18px;
    }}

    .summary-grid {{
      display: grid;
      grid-template-columns: repeat(6, minmax(0, 1fr));
      border: 1px solid var(--line);
      border-radius: 8px;
      overflow: hidden;
      margin-bottom: 22px;
    }}

    .summary-grid div {{
      min-height: 82px;
      padding: 14px;
      border-right: 1px solid var(--line);
      background: #fbfcfd;
    }}

    .summary-grid div:last-child {{
      border-right: 0;
    }}

    .summary-grid strong,
    .summary-grid span {{
      display: block;
    }}

    .summary-grid strong {{
      margin-bottom: 8px;
      font-size: 18px;
      overflow-wrap: anywhere;
    }}

    .summary-grid span {{
      color: var(--muted);
      font-size: 13px;
    }}

    .chart-wrap {{
      border: 1px solid var(--line);
      border-radius: 8px;
      overflow: hidden;
      background: white;
    }}

    img {{
      display: block;
      width: 100%;
      height: auto;
    }}

    @media (max-width: 760px) {{
      main {{
        width: min(100% - 20px, 1080px);
        padding: 20px 0;
      }}

      .search-panel,
      .weather-result {{
        padding: 18px;
      }}

      form,
      .result-header {{
        flex-direction: column;
      }}

      button {{
        width: 100%;
      }}

      .summary-grid {{
        grid-template-columns: repeat(2, minmax(0, 1fr));
      }}

      .summary-grid div {{
        border-right: 0;
        border-bottom: 1px solid var(--line);
      }}

      .summary-grid div:nth-last-child(-n+2) {{
        border-bottom: 0;
      }}
    }}
  </style>
</head>
<body>
  <main>
    <section class="search-panel">
      <h1>오늘 날씨 검색</h1>
      <p class="lead">도시나 지역명을 입력하면 Open-Meteo에서 오늘의 시간별 날씨를 가져와 기온 그래프로 보여줍니다.</p>
      <form method="get" action="/">
        <label for="location">위치</label>
        <input id="location" name="location" value="{safe_location}" placeholder="예: 서울, Busan, Tokyo, New York" autocomplete="off" required />
        <button type="submit">검색</button>
      </form>
      {error_html}
    </section>
    {result_html}
  </main>
</body>
</html>
"""


class WeatherRequestHandler(BaseHTTPRequestHandler):
    def do_GET(self) -> None:
        parsed = urlparse(self.path)

        if parsed.path not in {"/", "/index.html"}:
            self.send_error(HTTPStatus.NOT_FOUND, "Not found")
            return

        query = parse_qs(parsed.query)
        location = (query.get("location") or [""])[0].strip()
        result = None
        error = ""

        if location:
            try:
                result = fetch_weather_for_location(location)
            except Exception as exc:
                error = str(exc)

        body = render_page(location=location, result=result, error=error).encode("utf-8")
        self.send_response(HTTPStatus.OK)
        self.send_header("Content-Type", "text/html; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def log_message(self, format: str, *args: Any) -> None:
        print(f"{self.address_string()} - {format % args}")


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="오늘 날씨 검색 웹 페이지를 실행합니다.")
    parser.add_argument("--host", default="127.0.0.1")
    parser.add_argument("--port", type=int, default=8000)
    return parser.parse_args()


def main() -> None:
    args = parse_args()
    server = ThreadingHTTPServer((args.host, args.port), WeatherRequestHandler)
    print(f"Serving weather search page at http://{args.host}:{args.port}")
    server.serve_forever()


if __name__ == "__main__":
    main()
