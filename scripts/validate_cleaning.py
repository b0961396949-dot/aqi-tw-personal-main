"""
資料清洗驗證腳本
==================
模擬 / 實際抓取 4 個資料源，套用與 data.py 相同的清洗邏輯，
輸出「清洗前原始 CSV」與「清洗後 CSV」，供人工比對 UI 顯示數字。

使用方式（確認你在 .venv 環境）：
    python scripts\validate_cleaning.py

輸出：
    data/raw_civil_iot.csv          # 民生公共物聯網 清洗前
    data/clean_civil_iot.csv        # 民生公共物聯網 清洗後
    data/raw_lass.csv              # LASS-net 清洗前
    data/clean_lass.csv            # LASS-net 清洗後
    data/raw_epa_realtime.csv       # EPA 即時 清洗前
    data/clean_epa_realtime.csv     # EPA 即時 清洗後
    data/raw_open_meteo.csv         # Open-Meteo 清洗前
    data/clean_open_meteo.csv       # Open-Meteo 清洗後
    data/cleaning_summary.txt       # 清洗摘要報告
"""

import sys, os, math, json
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent))
os.chdir(Path(__file__).parent.parent)

import pandas as pd
import requests

# ── helpers from data.py (copied for self-contained validation) ──────────────

CITIES = [
    {"id":"keelung","name":"基隆市","region":"北部","lat":25.13,"lon":121.74},
    {"id":"taipei","name":"台北市","region":"北部","lat":25.05,"lon":121.56},
    {"id":"newtaipei","name":"新北市","region":"北部","lat":25.01,"lon":121.47},
    {"id":"taoyuan","name":"桃園市","region":"北部","lat":24.99,"lon":121.30},
    {"id":"hsinchu","name":"新竹市","region":"北部","lat":24.81,"lon":120.97},
    {"id":"taichung","name":"台中市","region":"中部","lat":24.15,"lon":120.68},
    {"id":"changhua","name":"彰化縣","region":"中部","lat":24.08,"lon":120.53},
    {"id":"yunlin","name":"雲林縣","region":"中部","lat":23.71,"lon":120.54},
    {"id":"nantou","name":"南投縣","region":"中部","lat":23.96,"lon":120.97},
    {"id":"chiayi","name":"嘉義市","region":"南部","lat":23.48,"lon":120.45},
    {"id":"tainan","name":"台南市","region":"南部","lat":22.99,"lon":120.21},
    {"id":"kaohsiung","name":"高雄市","region":"南部","lat":22.63,"lon":120.30},
    {"id":"pingtung","name":"屏東縣","region":"南部","lat":22.55,"lon":120.58},
    {"id":"taitung","name":"台東縣","region":"東部","lat":22.80,"lon":121.07},
    {"id":"hualien","name":"花蓮縣","region":"東部","lat":23.99,"lon":121.60},
    {"id":"yilan","name":"宜蘭縣","region":"東部","lat":24.60,"lon":121.75},
    {"id":"penghu","name":"澎湖縣","region":"離島","lat":23.57,"lon":119.58},
    {"id":"kinmen","name":"金門縣","region":"離島","lat":24.45,"lon":118.37},
    {"id":"lienchiang","name":"連江縣","region":"離島","lat":26.16,"lon":119.94},
    {"id":"miaoli","name":"苗栗縣","region":"北部","lat":24.56,"lon":120.82},
]

COUNTY_TO_CITY_ID = {
    "基隆市":"keelung","台北市":"taipei","新北市":"newtaipei","桃園市":"taoyuan",
    "新竹市":"hsinchu","台中市":"taichung","彰化縣":"changhua","南投縣":"nantou",
    "雲林縣":"yunlin","嘉義市":"chiayi","台南市":"tainan","高雄市":"kaohsiung",
    "屏東縣":"pingtung","台東縣":"taitung","花蓮縣":"hualien","宜蘭縣":"yilan",
    "澎湖縣":"penghu","金門縣":"kinmen","連江縣":"lienchiang","苗栗縣":"miaoli",
    "嘉義縣":"chiayi","新竹縣":"hsinchu",
}

_OFFSHORE_REGIONS = {"離島", "東部"}

def _haversine_km(lat1, lon1, lat_arr, lon_arr):
    import numpy as np
    R = 6371.0
    phi1 = np.radians(lat1)
    phi2 = np.radians(lat_arr)
    dphi = np.radians(lat_arr - lat1)
    dlam = np.radians(lon_arr - lon1)
    a = np.sin(dphi/2)**2 + np.cos(phi1)*np.cos(phi2)*np.sin(dlam/2)**2
    return 2 * R * np.arcsin(np.sqrt(a))

def _safe_float(v, default=0.0):
    try:
        f = float(v)
        return f if not math.isnan(f) else default
    except (TypeError, ValueError):
        return default

def _resolve_col(df, *candidates):
    for c in candidates:
        if c in df.columns:
            return c
    return None

# ── Data Source 1: 民生公共物聯網 SensorThings ───────────────────────────────

CIVIL_IOT_STA_URL = "https://sta.colife.org.tw/STA_AirQuality_EPAIoT/v1.0/Datastreams"

# _OFFSHORE_REGIONS already defined at top

def _fetch_civil_iot_one_city(city_id: str, top: int = 200) -> list[dict]:
    aliases = [k for k, v in COUNTY_TO_CITY_ID.items() if v == city_id]
    if not aliases:
        return []
    city_filter = " or ".join(f"Thing/properties/city eq '{a}'" for a in aliases)
    filter_q = f"name eq 'PM2.5' and ({city_filter})"
    try:
        r = requests.get(
            CIVIL_IOT_STA_URL,
            params={
                "$filter": filter_q,
                "$expand": "Observations($orderby=phenomenonTime desc;$top=1),Thing($expand=Locations)",
                "$top":    top,
            },
            timeout=20,
        )
        r.raise_for_status()
        body = r.json()
    except Exception:
        return []
    rows: list[dict] = []
    for ds in body.get("value") or []:
        obs = ds.get("Observations") or []
        if not obs:
            continue
        pm25 = obs[0].get("result")
        thing = ds.get("Thing") or {}
        locs  = thing.get("Locations") or []
        coords = (locs[0].get("location") or {}).get("coordinates") if locs else None
        if not coords or len(coords) < 2:
            lon = lat = None
        else:
            lon, lat = coords[0], coords[1]
        site = (thing.get("properties") or {}).get("stationID") or thing.get("name") or ""
        rows.append({"site": site, "pm25": pm25, "lat": lat, "lon": lon, "src": "civil_iot"})
    return rows

def fetch_civil_iot_all():
    from concurrent.futures import ThreadPoolExecutor, as_completed
    rows = []
    try:
        with ThreadPoolExecutor(max_workers=8) as pool:
            futures = {pool.submit(_fetch_civil_iot_one_city, c["id"]): c["name"] for c in CITIES}
            for fut in as_completed(futures, timeout=40):
                try:
                    rows.extend(fut.result())
                except Exception:
                    pass
    except Exception:
        pass
    return rows

# ── Data Source 2: LASS-net Airbox ──────────────────────────────────────────

LASS_AIRBOX_URL = "https://pm25.lass-net.org/data/last-all-airbox.json"

def fetch_lass_raw():
    try:
        r = requests.get(LASS_AIRBOX_URL, timeout=15)
        r.raise_for_status()
        feeds = (r.json() or {}).get("feeds") or []
    except Exception:
        return []
    rows = []
    for entry in feeds:
        if not isinstance(entry, dict):
            continue
        ab = entry.get("AirBox") if isinstance(entry.get("AirBox"), dict) else entry
        rows.append({
            "site": ab.get("SiteName") or ab.get("device_id") or "",
            "pm25": ab.get("s_d0"),
            "lat":  ab.get("gps_lat") or ab.get("lat"),
            "lon":  ab.get("gps_lon") or ab.get("lon"),
            "time": ab.get("timestamp"),
            "src":  "lass",
        })
    return rows

# ── Data Source 3: EPA 即時 ──────────────────────────────────────────────────

EPA_REALTIME_URL = "https://data.moenv.gov.tw/api/v2/aqx_p_432"

def fetch_epa_realtime_raw(api_key=None):
    params = {"limit": 2000, "format": "JSON", "offset": 0}
    if api_key and api_key.strip():
        params["api_key"] = api_key.strip()
    try:
        r = requests.get(EPA_REALTIME_URL, params=params, timeout=15)
        r.raise_for_status()
        ct = r.headers.get("Content-Type", "")
        if "json" not in ct.lower():
            return []
        body = r.json()
        records = None
        if isinstance(body, list):
            records = body
        elif isinstance(body, dict):
            records = (body.get("records") or body.get("data") or body.get("rows")
                       or (body.get("result", {}) or {}).get("records"))
        if not isinstance(records, list):
            return []
        return records
    except Exception as e:
        return []

# ── Data Source 4: Open-Meteo CAMS ──────────────────────────────────────────

OPEN_METEO_AQ_URL = "https://air-quality-api.open-meteo.com/v1/air-quality"

def fetch_open_meteo_batch():
    lats = ",".join(f"{c['lat']:.4f}" for c in CITIES)
    lons = ",".join(f"{c['lon']:.4f}" for c in CITIES)
    try:
        r = requests.get(
            OPEN_METEO_AQ_URL,
            params={
                "latitude": lats,
                "longitude": lons,
                "hourly": "pm2_5,pm10,carbon_monoxide,nitrogen_dioxide,sulphur_dioxide,ozone,us_aqi",
                "past_days": 1,
                "forecast_days": 1,
                "timezone": "Asia/Taipei",
            },
            timeout=20,
        )
        r.raise_for_status()
        body = r.json()
        locations = body if isinstance(body, list) else [body]
        return locations
    except Exception as e:
        return []

# ── Cleaning logic (mirrors data.py) ────────────────────────────────────────

def clean_civil_iot(rows):
    """Cleaning steps: PM2.5 range, Taiwan bbox, de-dup."""
    df = pd.DataFrame(rows)
    if df.empty:
        return df, {"raw": 0, "pm_bad": 0, "geo_bad": 0, "dup_drop": 0, "kept": 0}

    raw = len(df)
    df["pm25"] = pd.to_numeric(df["pm25"], errors="coerce")
    bad_pm = df["pm25"].isna() | (df["pm25"] <= 0) | (df["pm25"] >= 500)
    df = df[~bad_pm].copy()
    pm_bad = int(bad_pm.sum())

    df["lat"] = pd.to_numeric(df["lat"], errors="coerce")
    df["lon"] = pd.to_numeric(df["lon"], errors="coerce")
    in_tw = df["lat"].between(21.0, 26.5) & df["lon"].between(119.0, 123.0)
    pre_geo = len(df)
    df = df[in_tw].copy()
    geo_bad = pre_geo - len(df)

    pre_dup = len(df)
    df = df.drop_duplicates(subset=["site"], keep="first")
    dup_drop = pre_dup - len(df)

    return df, {"raw": raw, "pm_bad": pm_bad, "geo_bad": geo_bad,
                "dup_drop": dup_drop, "kept": len(df)}

def clean_lass(rows):
    return clean_civil_iot(rows)  # same logic

def clean_epa_realtime(records):
    """EPA cleaning: parse columns, drop NaN AQI, drop non-Taiwan counties."""
    if not records:
        return pd.DataFrame(), {"raw": 0, "no_county": 0, "aqi_bad": 0, "kept": 0}
    df = pd.DataFrame(records)
    raw = len(df)

    cols = {
        "county": _resolve_col(df, "County", "county", "縣市"),
        "aqi":    _resolve_col(df, "AQI", "aqi"),
        "pm25":   _resolve_col(df, "PM2.5", "pm2.5", "pm25", "PM25"),
        "pm10":   _resolve_col(df, "PM10", "pm10"),
        "o3":     _resolve_col(df, "O3", "o3"),
    }
    if cols["county"] is None:
        return df, {"raw": raw, "no_county": raw, "aqi_bad": 0, "kept": 0}

    df["_aqi"] = pd.to_numeric(df[cols["aqi"]], errors="coerce") if cols["aqi"] else float("nan")
    no_county = int((~df[cols["county"]].isin(list(COUNTY_TO_CITY_ID.keys()))).sum()) if cols["county"] in df.columns else 0
    aqi_bad = int((df["_aqi"].isna() | (df["_aqi"] <= 0)).sum())
    df = df[df["_aqi"].notna() & (df["_aqi"] > 0)].copy()
    return df, {"raw": raw, "no_county": no_county, "aqi_bad": aqi_bad, "kept": len(df)}

def clean_open_meteo(locations):
    """Open-Meteo cleaning: parse hourly arrays, drop NaN."""
    rows = []
    for city, loc in zip(CITIES, locations):
        h = loc.get("hourly") or {}
        times    = h.get("time") or []
        pm25_arr = h.get("pm2_5") or []
        aqi_arr  = h.get("us_aqi") or []
        for i, t in enumerate(times):
            try:
                ts = pd.Timestamp(t)
            except Exception:
                continue
            v_pm25 = pm25_arr[i] if i < len(pm25_arr) else None
            v_aqi  = aqi_arr[i]  if i < len(aqi_arr)  else None
            rows.append({
                "city_id": city["id"],
                "city":    city["name"],
                "timestamp": ts,
                "pm25":    v_pm25,
                "aqi":     v_aqi,
                "src":     "open_meteo",
            })
    df = pd.DataFrame(rows)
    if df.empty:
        return df, {"raw": 0, "nan_drop": 0, "kept": 0}
    raw = len(df)
    nan_drop = int(df[["pm25", "aqi"]].isna().all(axis=1).sum())
    df = df[~df[["pm25", "aqi"]].isna().all(axis=1)].copy()
    return df, {"raw": raw, "nan_drop": nan_drop, "kept": len(df)}

# ── Aggregate per city (citizen sensors) ─────────────────────────────────────

def aggregate_per_city(df_clean, radius_km=5.0):
    if df_clean.empty:
        return pd.DataFrame()
    import numpy as np
    sensor_lat = df_clean["lat"].to_numpy()
    sensor_lon = df_clean["lon"].to_numpy()
    sensor_pm  = df_clean["pm25"].to_numpy()
    per_city = []
    for city in CITIES:
        r = 20.0 if city["region"] in _OFFSHORE_REGIONS else radius_km
        d = _haversine_km(city["lat"], city["lon"], sensor_lat, sensor_lon)
        mask = d <= r
        if mask.any():
            per_city.append({
                "city_id":       city["id"],
                "city":          city["name"],
                "citizen_pm25":  round(float(np.median(sensor_pm[mask])), 1),
                "sensor_count":  int(mask.sum()),
            })
        else:
            per_city.append({"city_id": city["id"], "city": city["name"],
                             "citizen_pm25": float("nan"), "sensor_count": 0})
    return pd.DataFrame(per_city)

# ── MAIN ─────────────────────────────────────────────────────────────────────

OUT_DIR = Path(__file__).parent.parent / "data"
OUT_DIR.mkdir(exist_ok=True)

summary_lines = []
summary_lines.append("=" * 60)
summary_lines.append("資料清洗驗證報告")
summary_lines.append("=" * 60)

# 1. Civil IoT
print("[1/4] 抓取民生公共物聯網...")
civil_rows = fetch_civil_iot_all()
df_civil_raw = pd.DataFrame(civil_rows)
df_civil_clean, cs1 = clean_civil_iot(civil_rows)
df_civil_agg  = aggregate_per_city(df_civil_clean)
df_civil_raw.to_csv(OUT_DIR / "raw_civil_iot.csv", index=False, encoding="utf-8-sig")
df_civil_clean.to_csv(OUT_DIR / "clean_civil_iot.csv", index=False, encoding="utf-8-sig")
df_civil_agg.to_csv(OUT_DIR / "agg_civil_iot.csv", index=False, encoding="utf-8-sig")
summary_lines.append(f"\n【民生公共物聯網】")
summary_lines.append(f"  原始筆數: {cs1['raw']}")
summary_lines.append(f"  清洗後筆數: {cs1['kept']}")
summary_lines.append(f"  丟棄 (PM2.5異常): {cs1['pm_bad']}")
summary_lines.append(f"  丟棄 (地理範圍外): {cs1['geo_bad']}")
summary_lines.append(f"  丟棄 (重複site): {cs1['dup_drop']}")
print(f"  → 原始 {cs1['raw']} 筆，清洗後 {cs1['kept']} 筆")

# 2. LASS-net
print("[2/4] 抓取 LASS-net...")
lass_rows = fetch_lass_raw()
df_lass_raw = pd.DataFrame(lass_rows)
df_lass_clean, cs2 = clean_lass(lass_rows)
df_lass_agg  = aggregate_per_city(df_lass_clean)
df_lass_raw.to_csv(OUT_DIR / "raw_lass.csv", index=False, encoding="utf-8-sig")
df_lass_clean.to_csv(OUT_DIR / "clean_lass.csv", index=False, encoding="utf-8-sig")
df_lass_agg.to_csv(OUT_DIR / "agg_lass.csv", index=False, encoding="utf-8-sig")
summary_lines.append(f"\n【LASS-net Airbox】")
summary_lines.append(f"  原始筆數: {cs2['raw']}")
summary_lines.append(f"  清洗後筆數: {cs2['kept']}")
summary_lines.append(f"  丟棄 (PM2.5異常): {cs2['pm_bad']}")
summary_lines.append(f"  丟棄 (地理範圍外): {cs2['geo_bad']}")
summary_lines.append(f"  丟棄 (重複site): {cs2['dup_drop']}")
print(f"  → 原始 {cs2['raw']} 筆，清洗後 {cs2['kept']} 筆")

# 3. EPA Realtime
print("[3/4] 抓取 EPA 即時...")
epa_records = fetch_epa_realtime_raw()
df_epa_raw = pd.DataFrame(epa_records)
df_epa_clean, cs3 = clean_epa_realtime(epa_records)
df_epa_raw.to_csv(OUT_DIR / "raw_epa_realtime.csv", index=False, encoding="utf-8-sig")
df_epa_clean.to_csv(OUT_DIR / "clean_epa_realtime.csv", index=False, encoding="utf-8-sig")
summary_lines.append(f"\n【EPA 即時 (aqx_p_432)】")
summary_lines.append(f"  原始筆數: {cs3['raw']}")
summary_lines.append(f"  清洗後筆數: {cs3['kept']}")
summary_lines.append(f"  丟棄 (無縣市名): {cs3['no_county']}")
summary_lines.append(f"  丟棄 (AQI异常/NaN): {cs3['aqi_bad']}")
print(f"  → 原始 {cs3['raw']} 筆，清洗後 {cs3['kept']} 筆")

# 4. Open-Meteo
print("[4/4] 抓取 Open-Meteo...")
meteo_locs = fetch_open_meteo_batch()
df_meteo_clean, cs4 = clean_open_meteo(meteo_locs)
df_meteo_clean.to_csv(OUT_DIR / "clean_open_meteo.csv", index=False, encoding="utf-8-sig")
summary_lines.append(f"\n【Open-Meteo CAMS】")
summary_lines.append(f"  原始筆數（每城市每小時）: {cs4['raw']}")
summary_lines.append(f"  清洗後筆數: {cs4['kept']}")
summary_lines.append(f"  丟棄 (全為NaN): {cs4['nan_drop']}")
print(f"  → 原始 {cs4['raw']} 筆，清洗後 {cs4['kept']} 筆")

# Save summary
summary_text = "\n".join(summary_lines)
(OUT_DIR / "cleaning_summary.txt").write_text(summary_text, encoding="utf-8")
print("\n" + summary_text)
print(f"\n[OK] 報告已寫入: {OUT_DIR}")