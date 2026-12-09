import requests
from pydantic import BaseModel, Field, field_validator, ValidationError
from typing import NamedTuple
from pathlib import Path
import json
from dotenv import load_dotenv
import os
import argparse
from datetime import datetime, timezone

class Coordinates(NamedTuple):
    lat:float
    lon:float

class CityInput(BaseModel):
    name:str=Field(min_length=1)
    country:str=Field(min_length=2,max_length=2)

    @field_validator("name")
    @classmethod
    def validate_name(cls, value):
        if not value.strip():
            raise ValueError("Şehir adı boş olamaz.")
        return value.strip()

    @field_validator("country")
    @classmethod
    def validate_country(cls,value:str):
        return value.upper()
    

class WeatherSummary(BaseModel):
    city:str
    country:str
    coordinates:Coordinates
    temp:float
    feels_like:float
    humidity:float
    description:str
    umbrella_warning:bool


def load_cities(path: Path) -> list[CityInput]:
    cities=[]
    try:
        with open(path, "r", encoding="utf-8") as file:
            content=json.load(file)
            for item in content:
                cities.append(CityInput.model_validate(item))
        return cities
    except FileNotFoundError:
        raise RuntimeError("Dosya bulunamadı.")
    except ValidationError:
        raise RuntimeError("Veri beklenen formatta değil.")
    except ValueError:
        raise RuntimeError("Bozuk JSON verisi.")


def deduplicate_cities(cities: list[CityInput]) -> list[CityInput]:
    casefold_cities=set()
    unique_cities=[]
    for city in cities:
        if (city.name.casefold(), city.country.casefold()) in casefold_cities:
            continue
        casefold_cities.add((city.name.casefold(), city.country.casefold()))
        unique_cities.append(city)
    return unique_cities


def get_openweather_api_key() -> str:
    load_dotenv()
    api_key=os.getenv("OPENWEATHER_API_KEY")
    if not api_key:
        raise RuntimeError("OPENWEATHER_API_KEY bulunamadı.")
    return api_key

def create_session() -> requests.Session:
    session=requests.Session()
    session.headers.update({"Accept":"application/json", "User-Agent":"weather-comparator"})
    return session

def geocode_city(session, city: CityInput, api_key: str) -> Coordinates | None:
    try:
        params={"q": f"{city.name},{city.country}","limit":1, "appid":api_key}
        response=session.get("https://api.openweathermap.org/geo/1.0/direct", params=params,timeout=5)
        
        if response.status_code == 401:
            raise PermissionError("Geçersiz veya aktif olmayan API key.")
        elif response.status_code == 429:
            raise PermissionError("İstek limiti aşıldı.")
        elif response.status_code>= 500:
            raise RuntimeError("Sunucu hatası.")
        response.raise_for_status()

        data=response.json()
        if not data:
            return None
        return Coordinates(lat=data[0]["lat"], lon=data[0]["lon"])

    except requests.exceptions.Timeout:
        raise RuntimeError("Zaman aşımı hatası.")
    except requests.exceptions.ConnectionError:
        raise RuntimeError("Bağlantı hatası.")
    except requests.exceptions.HTTPError:
        raise RuntimeError("Beklenmeyen HTTP durum hatası.")
    except requests.exceptions.RequestException:
        raise RuntimeError("Genel ağ/istek hatası.")
    except ValueError:
        raise RuntimeError("Bozuk JSON verisi.")

def fetch_current_weather(session, coordinates: Coordinates, api_key: str) -> dict:
    try:
        params={"lat":coordinates.lat, "lon":coordinates.lon, "units":"metric","lang":"tr", "appid":api_key}
        response=session.get("https://api.openweathermap.org/data/2.5/weather", params=params, timeout=5)

        if response.status_code == 401:
            raise PermissionError("Geçersiz veya aktif olmayan API key.")
        elif response.status_code == 429:
            raise PermissionError("İstek limiti aşıldı.")
        elif response.status_code==500:
            raise RuntimeError("Sunucu hatası.")
        response.raise_for_status()
        return response.json()

    except requests.exceptions.Timeout:
        raise RuntimeError("Zaman aşımı hatası.")
    except requests.exceptions.ConnectionError:
        raise RuntimeError("Bağlantı hatası.")
    except requests.exceptions.HTTPError:
        raise RuntimeError("Beklenmeyen HTTP durum hatası.")
    except requests.exceptions.RequestException:
        raise RuntimeError("Genel ağ/istek hatası.")
    except ValueError:
        raise RuntimeError("Bozuk JSON verisi.")
    

def build_weather_summary(city, coordinates, data) -> WeatherSummary:
    return WeatherSummary(
        city=city.name,
        country=city.country,
        coordinates=coordinates,
        temp=data["main"]["temp"],
        feels_like=data["main"]["feels_like"],
        humidity=data["main"]["humidity"],
        description=data["weather"][0]["description"],
        umbrella_warning=needs_umbrella(data)
    )

def needs_umbrella(data: dict) -> bool:
    if data.get("weather")[0]["main"] in {"Rain", "Drizzle","Thunderstorm"}:
        return True
    return False

def build_report(results, errors) -> dict:
    res=[item.model_dump() for item in results]
    report={"results": res, "errors":errors}
    return {
        "generated_at_utc": datetime.now(timezone.utc).isoformat(),
        "source": "OpenWeather",
        "successful_count": len(results),
        "error_count": len(errors),
        "results": res,
        "errors": errors,
    }

def write_report(path: Path, report: dict) -> None:
    with open(path, "w", encoding="utf-8") as file:
            json.dump(report, file, ensure_ascii=False, indent=2)

def print_comparison(results, errors) -> None:
    for item in results:
        print("Şehir: ", item.city)
        print("Ülke: ", item.country)
        print("Sıcaklık: ", item.temp)
        print("Hissedilen sıcaklık: ", item.feels_like)
        print("Açıklama: ", item.description)
        print("Nem: ", item.humidity)
        if item.umbrella_warning:
            print("Şemsiye önerilir")
        else:
            print("Şemsiye gerekmiyor")
        print("\n")

    if errors:
        print("Hatalar: ",errors)


def main():
    parser=argparse.ArgumentParser()
    parser.add_argument("--input", type=Path, required=True)
    parser.add_argument("--output",type=Path, required=True)
    parser.add_argument("--min-temp", type=float)
    args=parser.parse_args()

    try:
        cities=load_cities(args.input)
        cities=deduplicate_cities(cities)
        api_key=get_openweather_api_key()

    except RuntimeError as err:
        print(err)
        return

    results=[]
    errors=[]
    try:
        with create_session() as session:
            for city in cities:
                try:
                    coords=geocode_city(session, city, api_key)
                    if coords is None:
                        errors.append({"city": city.name, "country": city.country, "error": "Şehir bulunamadı."})
                        continue
                    data=fetch_current_weather(session, coords, api_key)
                    results.append(build_weather_summary(city,coords,data))
                except RuntimeError as err:
                    errors.append({"city": city.name, "country": city.country, "error": err})

    except PermissionError as err:
        print(err)
        return

    if args.min_temp is not None:
        filtered_results=[]
        for item in results:
            if item.temp>=args.min_temp:
                filtered_results.append(item)
        results=filtered_results

    results=sorted(results,key=lambda x: x.temp, reverse=True)
    report= build_report(results, errors)
    write_report(args.output, report)
    print_comparison(results, errors)
         

if __name__=="__main__":main()