from flask import Flask, request, jsonify, render_template_string
import requests

app = Flask(__name__)

# -------------------------- 数据映射 --------------------------
WEATHER_CODE_MAP = {
    0: "晴朗", 1: "大部晴朗", 2: "局部多云", 3: "阴天",
    45: "有雾", 48: "雾凇",
    51: "小毛毛雨", 53: "中毛毛雨", 55: "大毛毛雨",
    56: "冻毛毛雨", 57: "强冻毛毛雨",
    61: "小雨", 63: "中雨", 65: "大雨",
    66: "冻雨", 67: "强冻雨",
    71: "小雪", 73: "中雪", 75: "大雪", 77: "雪粒",
    80: "小阵雨", 81: "中阵雨", 82: "大阵雨",
    85: "小阵雪", 86: "大阵雪",
    95: "雷暴", 96: "雷暴伴小冰雹", 99: "雷暴伴大冰雹"
}

def get_wind_direction(degree):
    directions = ["北风", "东北风", "东风", "东南风",
                  "南风", "西南风", "西风", "西北风"]
    return directions[round(degree / 45) % 8]

def get_weather_desc(code):
    return WEATHER_CODE_MAP.get(code, f"未知天气({code})")

# -------------------------- 核心函数 --------------------------
def get_city_coordinates(city_name):
    url = "https://geocoding-api.open-meteo.com/v1/search"
    params = {"name": city_name, "count": 1, "language": "zh", "format": "json"}
    try:
        resp = requests.get(url, params=params, timeout=10)
        resp.raise_for_status()
        data = resp.json()
        if "results" not in data or len(data["results"]) == 0:
            return None
        item = data["results"][0]
        return {
            "name": item["name"],
            "latitude": item["latitude"],
            "longitude": item["longitude"],
            "admin1": item.get("admin1", ""),
            "country": item.get("country", "")
        }
    except:
        return None

def fetch_weather_data(city_info):
    url = "https://api.open-meteo.com/v1/forecast"
    params = {
        "latitude": city_info["latitude"],
        "longitude": city_info["longitude"],
        "current": ["temperature_2m", "relative_humidity_2m",
                    "apparent_temperature", "wind_speed_10m",
                    "wind_direction_10m", "weather_code", "precipitation"],
        "daily": ["temperature_2m_max", "temperature_2m_min",
                  "weather_code", "precipitation_sum", "wind_speed_10m_max"],
        "timezone": "Asia/Shanghai",
        "forecast_days": 7
    }
    try:
        resp = requests.get(url, params=params, timeout=10)
        resp.raise_for_status()
        return resp.json()
    except:
        return None

# -------------------------- 网页接口 --------------------------
@app.route("/api/weather", methods=["GET"])
def api_weather():
    city = request.args.get("city", "").strip()
    if not city:
        return jsonify({"success": False, "msg": "请输入城市名"})

    city_info = get_city_coordinates(city)
    if not city_info:
        return jsonify({"success": False, "msg": "未找到该城市，请检查名称"})

    data = fetch_weather_data(city_info)
    if not data:
        return jsonify({"success": False, "msg": "天气查询失败，请稍后重试"})

    cur = data["current"]
    full_name = city_info["name"]
    if city_info["admin1"]:
        full_name += f" · {city_info['admin1']}"
    if city_info["country"]:
        full_name += f" ({city_info['country']})"

    current = {
        "city": full_name,
        "weather": get_weather_desc(cur["weather_code"]),
        "temp": cur["temperature_2m"],
        "feels_like": cur["apparent_temperature"],
        "humidity": cur["relative_humidity_2m"],
        "wind_speed": cur["wind_speed_10m"],
        "wind_dir": get_wind_direction(cur["wind_direction_10m"]),
        "precip": cur["precipitation"],
        "update_time": cur["time"]
    }

    daily = []
    d = data["daily"]
    for i in range(len(d["time"])):
        daily.append({
            "date": d["time"][i],
            "weather": get_weather_desc(d["weather_code"][i]),
            "temp_max": d["temperature_2m_max"][i],
            "temp_min": d["temperature_2m_min"][i],
            "precip": d["precipitation_sum"][i],
            "wind_max": d["wind_speed_10m_max"][i]
        })

    return jsonify({"success": True, "current": current, "daily": daily})

# -------------------------- 优化版前端页面 --------------------------
INDEX_HTML = """
<!DOCTYPE html>
<html lang="zh-CN">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0, maximum-scale=1.0, user-scalable=no">
    <title>天气查询</title>
    <style>
        * { margin: 0; padding: 0; box-sizing: border-box; -webkit-tap-highlight-color: transparent; }
        body {
            font-family: -apple-system, BlinkMacSystemFont, "PingFang SC", "Helvetica Neue", sans-serif;
            background: linear-gradient(160deg, #1e3c72 0%, #2a5298 100%);
            min-height: 100vh;
            padding: 20px 16px 40px;
            color: #fff;
        }
        .container {
            max-width: 480px;
            margin: 0 auto;
        }
        .header {
            text-align: center;
            margin-bottom: 24px;
            padding-top: 10px;
        }
        .header h1 {
            font-size: 26px;
            font-weight: 500;
            letter-spacing: 2px;
        }
        .header p {
            font-size: 13px;
            opacity: 0.7;
            margin-top: 6px;
        }

        /* 搜索框 */
        .search-box {
            display: flex;
            gap: 10px;
            margin-bottom: 24px;
            background: rgba(255,255,255,0.15);
            backdrop-filter: blur(10px);
            border-radius: 14px;
            padding: 8px;
        }
        input {
            flex: 1;
            padding: 12px 14px;
            background: transparent;
            border: none;
            color: #fff;
            font-size: 16px;
            outline: none;
        }
        input::placeholder { color: rgba(255,255,255,0.6); }
        button {
            padding: 0 22px;
            background: rgba(255,255,255,0.25);
            color: #fff;
            border: none;
            border-radius: 10px;
            font-size: 15px;
            font-weight: 500;
            cursor: pointer;
            transition: background 0.2s;
        }
        button:active { background: rgba(255,255,255,0.4); }

        /* 加载动画 */
        .loading {
            text-align: center;
            padding: 40px 0;
            display: none;
        }
        .spinner {
            width: 36px;
            height: 36px;
            border: 3px solid rgba(255,255,255,0.2);
            border-top-color: #fff;
            border-radius: 50%;
            margin: 0 auto 12px;
            animation: spin 0.8s linear infinite;
        }
        @keyframes spin { to { transform: rotate(360deg); } }
        .loading-text { font-size: 14px; opacity: 0.8; }

        /* 错误提示 */
        .error {
            background: rgba(231, 76, 60, 0.2);
            border: 1px solid rgba(231, 76, 60, 0.4);
            color: #ffcccc;
            text-align: center;
            padding: 16px;
            border-radius: 12px;
            margin-bottom: 16px;
            display: none;
            font-size: 14px;
        }

        /* 当前天气卡片 */
        .current-card {
            background: linear-gradient(135deg, rgba(255,255,255,0.2), rgba(255,255,255,0.08));
            backdrop-filter: blur(20px);
            border-radius: 20px;
            padding: 28px 24px;
            margin-bottom: 20px;
            border: 1px solid rgba(255,255,255,0.18);
            display: none;
            animation: fadeIn 0.4s ease;
        }
        @keyframes fadeIn {
            from { opacity: 0; transform: translateY(10px); }
            to { opacity: 1; transform: translateY(0); }
        }
        .city-name {
            font-size: 20px;
            font-weight: 500;
            margin-bottom: 4px;
        }
        .update-time {
            font-size: 12px;
            opacity: 0.6;
            margin-bottom: 16px;
        }
        .temp-main {
            font-size: 64px;
            font-weight: 200;
            line-height: 1;
            margin-bottom: 6px;
        }
        .weather-desc {
            font-size: 18px;
            opacity: 0.9;
            margin-bottom: 20px;
        }
        .detail-grid {
            display: grid;
            grid-template-columns: 1fr 1fr;
            gap: 12px;
            padding-top: 16px;
            border-top: 1px solid rgba(255,255,255,0.15);
        }
        .detail-item {
            font-size: 14px;
        }
        .detail-label {
            opacity: 0.6;
            font-size: 12px;
            margin-bottom: 2px;
        }

        /* 7天预报 */
        .forecast-card {
            background: rgba(255,255,255,0.1);
            backdrop-filter: blur(10px);
            border-radius: 16px;
            padding: 20px;
            border: 1px solid rgba(255,255,255,0.1);
            display: none;
            animation: fadeIn 0.5s ease 0.1s both;
        }
        .forecast-title {
            font-size: 16px;
            font-weight: 500;
            margin-bottom: 14px;
            padding-left: 4px;
        }
        .day-row {
            display: flex;
            align-items: center;
            padding: 12px 4px;
            border-bottom: 1px solid rgba(255,255,255,0.08);
            font-size: 14px;
        }
        .day-row:last-child { border-bottom: none; }
        .day-date {
            width: 70px;
            opacity: 0.8;
        }
        .day-weather {
            flex: 1;
            opacity: 0.9;
        }
        .day-temp {
            text-align: right;
            min-width: 90px;
        }
        .day-temp .low { opacity: 0.6; margin-left: 6px; }

        .footer {
            text-align: center;
            margin-top: 30px;
            font-size: 12px;
            opacity: 0.4;
        }
    </style>
</head>
<body>
    <div class="container">
        <div class="header">
            <h1>🌤️ 天气查询</h1>
            <p>全球城市 · 实时天气 · 七日预报</p>
        </div>

        <div class="search-box">
            <input type="text" id="cityInput" placeholder="输入城市名，如：邯郸" />
            <button onclick="queryWeather()">查询</button>
        </div>

        <div class="loading" id="loadingBox">
            <div class="spinner"></div>
            <div class="loading-text">正在获取天气信息...</div>
        </div>

        <div class="error" id="errorBox"></div>

        <div class="current-card" id="currentBox">
            <div class="city-name" id="cityName"></div>
            <div class="update-time" id="updateTime"></div>
            <div class="temp-main" id="tempVal"></div>
            <div class="weather-desc" id="weatherDesc"></div>
            <div class="detail-grid">
                <div class="detail-item">
                    <div class="detail-label">体感温度</div>
                    <div><span id="feelsLike"></span> ℃</div>
                </div>
                <div class="detail-item">
                    <div class="detail-label">相对湿度</div>
                    <div><span id="humidity"></span> %</div>
                </div>
                <div class="detail-item">
                    <div class="detail-label">风速</div>
                    <div><span id="windSpeed"></span> km/h</div>
                </div>
                <div class="detail-item">
                    <div class="detail-label">风向</div>
                    <div id="windDir"></div>
                </div>
            </div>
        </div>

        <div class="forecast-card" id="forecastBox">
            <div class="forecast-title">未来 7 天预报</div>
            <div id="dailyList"></div>
        </div>

        <div class="footer">数据来源：Open-Meteo</div>
    </div>

    <script>
        const WEEK_DAYS = ['周日', '周一', '周二', '周三', '周四', '周五', '周六'];

        function formatDate(dateStr) {
            const d = new Date(dateStr);
            const month = d.getMonth() + 1;
            const day = d.getDate();
            const week = WEEK_DAYS[d.getDay()];
            return `${month}月${day}日 ${week}`;
        }

        function formatUpdateTime(timeStr) {
            return '更新于 ' + timeStr.replace('T', ' ');
        }

        async function queryWeather() {
            const city = document.getElementById('cityInput').value.trim();
            if (!city) {
                showError('请输入城市名');
                return;
            }

            // 显示加载，隐藏其他内容
            document.getElementById('errorBox').style.display = 'none';
            document.getElementById('currentBox').style.display = 'none';
            document.getElementById('forecastBox').style.display = 'none';
            document.getElementById('loadingBox').style.display = 'block';

            try {
                const res = await fetch(`/api/weather?city=${encodeURIComponent(city)}`);
                const data = await res.json();

                document.getElementById('loadingBox').style.display = 'none';

                if (!data.success) {
                    showError(data.msg);
                    return;
                }

                renderCurrent(data.current);
                renderForecast(data.daily);
            } catch (e) {
                document.getElementById('loadingBox').style.display = 'none';
                showError('网络请求失败，请检查网络后重试');
            }
        }

        function renderCurrent(cur) {
            document.getElementById('cityName').textContent = cur.city;
            document.getElementById('updateTime').textContent = formatUpdateTime(cur.update_time);
            document.getElementById('tempVal').textContent = cur.temp + '°';
            document.getElementById('weatherDesc').textContent = cur.weather;
            document.getElementById('feelsLike').textContent = cur.feels_like;
            document.getElementById('humidity').textContent = cur.humidity;
            document.getElementById('windSpeed').textContent = cur.wind_speed;
            document.getElementById('windDir').textContent = cur.wind_dir;
            document.getElementById('currentBox').style.display = 'block';
        }

        function renderForecast(daily) {
            let html = '';
            daily.forEach(day => {
                html += `
                <div class="day-row">
                    <div class="day-date">${formatDate(day.date).split(' ')[1]}</div>
                    <div class="day-weather">${day.weather}</div>
                    <div class="day-temp">
                        ${day.temp_max}°
                        <span class="low">${day.temp_min}°</span>
                    </div>
                </div>`;
            });
            document.getElementById('dailyList').innerHTML = html;
            document.getElementById('forecastBox').style.display = 'block';
        }

        function showError(msg) {
            const box = document.getElementById('errorBox');
            box.textContent = msg;
            box.style.display = 'block';
        }

        // 回车查询
        document.getElementById('cityInput').addEventListener('keydown', e => {
            if (e.key === 'Enter') queryWeather();
        });

        // 页面加载默认查询邯郸
        window.addEventListener('load', () => {
            document.getElementById('cityInput').value = '邯郸';
            queryWeather();
        });
    </script>
</body>
</html>
"""

@app.route("/")
def index():
    return render_template_string(INDEX_HTML)

if __name__ == "__main__":
    app.run(host="0.0.0.0", port=5000, debug=False)
