import requests
from dotenv import load_dotenv
import os
import sys
import argparse

def get_openweather_api_key() -> str:
    load_dotenv()
    api_key=os.getenv("OPENWEATHER_API_KEY")
    if not api_key:
        raise RuntimeError("OPENWEATHER_API_KEY bulunamadı. https://openweathermap.org/ adresinden ücretsiz anahtar alabilirsiniz.")
    return api_key

def validate_coordinates(lat: float, lon: float) -> None:
    if lat<-90 or lat>90:
        raise RuntimeError("Enlem (lat) değeri -90 ile 90 aralığında olmalı.")
    elif lon<-180 or lon>180:
        raise RuntimeError("Boylam (lon) değeri -180 ile 180 aralığında olmalı.")

def fetch_current_weather(lat: float, lon: float, api_key: str) -> dict:
    try:
        params={"lat":lat, "lon":lon, "appid":api_key, "units":"metric", "lang":"tr"}
        response=requests.get("https://api.openweathermap.org/data/2.5/weather", params=params, timeout=5)
        if response.status_code==401:
            raise RuntimeError("Anahtar eksik, hatalı veya henüz etkinleştirilmemiş.")
        elif response.status_code==429:
            raise RuntimeError("İstek sınırı aşılmış olabilir.")

        response.raise_for_status()
        return response.json()

    except requests.exceptions.Timeout:
        raise RuntimeError("İstek zaman aşımına uğradı.")
    except requests.exceptions.ConnectionError:
        raise RuntimeError("Sunucuya bağlanılamadı. İnternet bağlantınızı kontrol edin.")
    except requests.exceptions.RequestException:
        raise RuntimeError("Sunucu hatası veya ağ kopması.")
    except ValueError:
        raise RuntimeError("Bozuk JSON verisi.")

def build_weather_summary(data: dict) -> dict:
    weather=(data.get("weather") or [{}])[0]

    main_data=data.get("main") or {}
    wind_data=data.get("wind") or {}
    rain_data=data.get("rain") or {}

    weather_summary={"konum": data.get("name") or "Bilinmiyor",
                     "açıklama": weather.get("description") or "Bilinmiyor",
                     "sıcaklık": main_data.get("temp"),
                     "hissedilen sıcaklık": main_data.get("feels_like"),
                     "nem":main_data.get("humidity"),
                     "basınç":main_data.get("pressure"),
                     "rüzgar hızı": wind_data.get("speed"),
                     "1 saat yağmur": rain_data["1h"] if "1h" in rain_data else "Yağış bilgisi yok."}
    return weather_summary

def print_weather_summary(summary: dict) -> None:
    for k, v in summary.items():
        print(f"{k}: {v}")

def main():
    parser=argparse.ArgumentParser()
    parser.add_argument("--lat",type=float, required=True)
    parser.add_argument("--lon", type=float, required=True)
    args=parser.parse_args()
    try:
        api_key=get_openweather_api_key()
        validate_coordinates(args.lat, args.lon)
        data= fetch_current_weather(args.lat, args.lon,api_key)
        summary=build_weather_summary(data)
        print_weather_summary(summary)
    except RuntimeError as err:
        print(err)

if __name__=="__main__": main()
