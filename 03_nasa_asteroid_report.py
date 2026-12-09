import requests
import sys
from datetime import datetime, date
from dotenv import load_dotenv
import os


def parse_date(value: str) -> date:
    dt = date.fromisoformat(value)
    return dt


def validate_date_range(start: date, end: date) -> None:
    if start > end:
        raise ValueError("Başlangıç tarihi, bitiş tarihinden önce olmalı.")
    elif (end-start).days>7:
        raise ValueError("Aralık en fazla 7 gün olmalı.")

def get_nasa_api_key() -> str:
    load_dotenv()
    api_key = os.getenv("NASA_API_KEY")
    if not api_key:
        raise RuntimeError("NASA_API_KEY bulunamadı. https://api.nasa.gov/ adresinden ücretsiz anahtar alabilir veya deneme amaçlı .env dosyasına NASA_API_KEY=DEMO_KEY ekleyebilirsiniz")
    return api_key

def fetch_asteroids(start: date, end: date, api_key: str) -> tuple[dict, dict]:

    try:
        params={"start_date": start, "end_date":end, "api_key": api_key}
        response=requests.get("https://api.nasa.gov/neo/rest/v1/feed", params=params, timeout=5)

        if response.status_code==401:
            raise RuntimeError("401: Erişmeye çalıştığınız sayfa veya kaynak için geçerli kimlik doğrulama bilgilerinin eksik ya da hatalı.")
        elif response.status_code==403:
            raise RuntimeError("403: Bu kaynağa erişmeye izniniz yok.")
        elif response.status_code==429:
            raise RuntimeError("429: Limit aşımı.")

        response.raise_for_status()
        return response.json(), dict(response.headers)
    except requests.exceptions.RequestException as err:
        raise RuntimeError("Sunucu hatası veya ağ kopması")
    except ValueError as err:
        raise RuntimeError("Bozuk JSON verisi")
    

def build_asteroid_report(data: dict) -> dict:
    asteroid_count=0
    potentially_hazardous_asteroid=0
    max_estimated_diameter=None
    max_estimated_diameter_name=None
    closest_asteroid_data={}

    near_earth_objects= data.get("near_earth_objects",{})

    for dt, objects in near_earth_objects.items():
        for obj in objects:
            asteroid_count+=1
            if obj.get("is_potentially_hazardous_asteroid"):
                potentially_hazardous_asteroid+=1
            if (max_estimated_diameter is None) or (float(obj.get("estimated_diameter")["kilometers"]["estimated_diameter_max"]) > max_estimated_diameter):
                max_estimated_diameter=float(obj.get("estimated_diameter")["kilometers"]["estimated_diameter_max"])
                max_estimated_diameter_name=obj.get("name")

            for approach in obj.get("close_approach_data"):
                if ("closest_asteroid_distance" not in closest_asteroid_data) or (float(approach["miss_distance"]["kilometers"]) <  closest_asteroid_data.get("closest_asteroid_distance")):
                    closest_asteroid_data["closest_asteroid_distance"]=float(approach["miss_distance"]["kilometers"])
                    closest_asteroid_data["closest_asteroid_date"]=approach.get("close_approach_date_full")
                    closest_asteroid_data["closest_asteroid_name"]=obj.get("name")

    return {"asteroid_count":asteroid_count,
        "potentially_hazardous_asteroid":potentially_hazardous_asteroid,
        "max_estimated_diameter":max_estimated_diameter,
        "max_estimated_diameter_name":max_estimated_diameter_name,
        "closest_asteroid_data":closest_asteroid_data}

def print_asteroid_report(report: dict, response_headers: dict) -> None:
    for k,v in report.items():
        print(f"{k}:{v}")

    print(f"Ratelimit Remaining: {response_headers.get("X-Ratelimit-Remaining") or "Bilinmiyor"}")
    print(f"Ratelimit Limit: {response_headers.get("X-Ratelimit-Limit") or "Bilinmiyor"}")

def main():
    try:
        if len(sys.argv) < 3:
            print("Doğru kullanım: python 03_nasa_asteroid_report.py <start_date> <end_date>")
            return
        start_date=parse_date(sys.argv[1])
        end_date=parse_date(sys.argv[2])
        validate_date_range(start_date, end_date)

        data, response_headers = fetch_asteroids(start_date, end_date ,get_nasa_api_key())
        report=build_asteroid_report(data)
        report["date_range"]=f"{start_date} - {end_date}"
        print_asteroid_report(report, response_headers)
    except (RuntimeError, ValueError) as err:
        print(err)

if __name__=="__main__":
    main()