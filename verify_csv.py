import csv

print("=== raw_lass.csv analysis ===")
with open('C:\\Users\\b0961\\Desktop\\aqi-tw-personal-main\\data\\raw_lass.csv', 'r', encoding='utf-8') as f:
    reader = csv.DictReader(f)
    rows = list(reader)
    print(f'Total rows: {len(rows)}')

    bad_pm25 = [r for r in rows if r.get('pm25','') and (float(r['pm25']) <= 0 or float(r['pm25']) >= 500)]
    print(f'PM2.5 <=0 or >=500: {len(bad_pm25)}')
    if bad_pm25:
        for r in bad_pm25[:5]:
            print(f"  lat={r.get('lat')}, lon={r.get('lon')}, pm25={r.get('pm25')}")

    geo_bad = [r for r in rows if r.get('lat','') and r.get('lon','') and (float(r['lat']) < 21 or float(r['lon']) > 123)]
    print(f'Geographic outliers (lat<21 or lon>123): {len(geo_bad)}')
    if geo_bad:
        for r in geo_bad[:3]:
            print(f"  lat={r.get('lat')}, lon={r.get('lon')}, pm25={r.get('pm25')}")

print()
print("=== clean_lass.csv analysis ===")
with open('C:\\Users\\b0961\\Desktop\\aqi-tw-personal-main\\data\\clean_lass.csv', 'r', encoding='utf-8') as f:
    reader = csv.DictReader(f)
    rows = list(reader)
    print(f'Total rows: {len(rows)}')
    bad_pm25 = [r for r in rows if r.get('pm25','') and (float(r['pm25']) <= 0 or float(r['pm25']) >= 500)]
    print(f'PM2.5 <=0 or >=500 remaining: {len(bad_pm25)}')
    geo_bad = [r for r in rows if r.get('lat','') and r.get('lon','') and (float(r['lat']) < 21 or float(r['lon']) > 123)]
    print(f'Geographic outliers remaining: {len(geo_bad)}')

print()
print("=== clean_open_meteo.csv analysis ===")
with open('C:\\Users\\b0961\\Desktop\\aqi-tw-personal-main\\data\\clean_open_meteo.csv', 'r', encoding='utf-8') as f:
    reader = csv.DictReader(f)
    rows = list(reader)
    print(f'Total rows: {len(rows)}')
    if 'pm25' in rows[0] if rows else False:
        bad = [r for r in rows if r.get('pm25','') and (float(r['pm25']) < 0 or float(r['pm25']) >= 500)]
        print(f'PM2.5 <0 or >=500: {len(bad)}')
    else:
        print("No pm25 column, columns:", list(rows[0].keys()) if rows else "empty")