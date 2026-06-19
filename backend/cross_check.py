import urllib.request
import json

LOCATIONS = {
    "New Delhi": (28.6139, 77.2090),
    "Amritsar": (31.6340, 74.8723),
    "Ludhiana": (30.9010, 75.8573),
    "Patna": (25.5941, 85.1376),
    "Ranchi": (23.3441, 85.3096),
    "Guwahati": (26.1445, 91.7362),
    "Mumbai": (19.0760, 72.8777),
    "Bengaluru": (12.9716, 77.5946),
    "Chennai": (13.0827, 80.2707)
}

def fetch_local_api(name, lat, lon):
    try:
        url = f"http://localhost:8000/api/aqi?lat={lat}&lon={lon}"
        req = urllib.request.Request(url)
        with urllib.request.urlopen(req, timeout=3) as res:
            data = json.loads(res.read().decode())
            return {
                "aqi": data["overall_aqi"],
                "pm25": data["pollutants"]["pm25"],
                "no2": data["pollutants"]["no2"],
                "o3": data["pollutants"]["o3"],
                "category": data["health_category"]
            }
    except Exception as e:
        return {"error": str(e)}

def generate_report():
    print("| City | Coordinates | Active AQI | PM2.5 (µg/m³) | NO2 (µg/m³) | Category |")
    print("| :--- | :--- | :--- | :--- | :--- | :--- |")
    for name, coords in LOCATIONS.items():
        res = fetch_local_api(name, coords[0], coords[1])
        if "error" not in res:
            print(f"| {name} | `{coords[0]}, {coords[1]}` | **{res['aqi']}** | {res['pm25']} | {res['no2']} | {res['category']} |")
        else:
            print(f"| {name} | `{coords[0]}, {coords[1]}` | Error: {res['error']} | - | - | - |")

if __name__ == "__main__":
    generate_report()
