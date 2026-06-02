import csv

print("=== raw_civil_iot.csv analysis ===")
with open('C:\\Users\\b0961\\Desktop\\aqi-tw-personal-main\\data\\raw_civil_iot.csv', 'r', encoding='utf-8') as f:
    rows = list(csv.DictReader(f))
print(f'Total rows: {len(rows)}')

bad_pm25 = [r for r in rows if r.get('pm25','') and (float(r['pm25']) <= 0 or float(r['pm25']) >= 500)]
print(f'PM2.5 <=0 or >=500: {len(bad_pm25)}')
if bad_pm25:
    for r in bad_pm25[:3]:
        print(f"  pm25={r.get('pm25')}, lat={r.get('lat')}, lon={r.get('lon')}")

print()
print("=== clean_civil_iot.csv analysis ===")
with open('C:\\Users\\b0961\\Desktop\\aqi-tw-personal-main\\data\\clean_civil_iot.csv', 'r', encoding='utf-8') as f:
    rows = list(csv.DictReader(f))
print(f'Total rows: {len(rows)}')
bad_pm25 = [r for r in rows if r.get('pm25','') and (float(r['pm25']) <= 0 or float(r['pm25']) >= 500)]
print(f'PM2.5 <=0 or >=500 remaining: {len(bad_pm25)}')

print()
print("=== cleaning_summary.txt ===")
with open('C:\\Users\\b0961\\Desktop\\aqi-tw-personal-main\\data\\cleaning_summary.txt', 'r', encoding='utf-8') as f:
    print(f.read())