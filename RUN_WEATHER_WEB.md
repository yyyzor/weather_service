# 날씨 검색 웹 페이지 실행 방법

이 프로젝트는 Open-Meteo API로 오늘 시간별 날씨를 불러오고, Matplotlib 그래프를 웹 페이지에 표시합니다.

## 1. 가상환경 만들기

```bash
python3 -m venv .venv
```

## 2. 필요한 패키지 설치

```bash
.venv/bin/python -m pip install -r requirements.txt
```

## 3. 웹 서버 실행

```bash
.venv/bin/python weather_web.py --port 8000
```

## 4. 웹 페이지 열기

브라우저에서 아래 주소로 접속합니다.

```text
http://127.0.0.1:8000
```

검색 예시:

```text
http://127.0.0.1:8000/?location=서울
```

서버를 종료하려면 터미널에서 `Ctrl + C`를 누르면 됩니다.

## Vercel 배포

이 프로젝트는 Vercel 배포를 위해 아래 파일을 포함합니다.

- `index.html`: Vercel에서 제공할 정적 웹 페이지
- `api/weather.py`: Vercel Python Function
- `vercel.json`: Vercel 함수 설정
- `.vercelignore`: 배포에서 제외할 로컬 파일 목록
- `.python-version`: Vercel Python 런타임 버전

Vercel CLI가 없다면 먼저 설치합니다.

```bash
npm install -g vercel
```

배포는 프로젝트 폴더에서 실행합니다.

```bash
cd /Users/ej/Desktop/agent_demo
vercel
```

프로덕션 배포:

```bash
vercel --prod
```

Vercel에 올라간 뒤에는 배포 URL에서 바로 검색 페이지를 열 수 있습니다.
