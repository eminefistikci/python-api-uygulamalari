import requests
import sys
import os
from datetime import datetime, timezone
from dotenv import load_dotenv


def build_headers(token: str | None) -> dict[str, str]:
    headers={"Accept": "application/vnd.github+json", "X-GitHub-Api-Version": "2026-03-10"}
    if token:
        headers["Authorization"]=f"Bearer {token}"
    return headers

def fetch_repository(owner: str, repo: str, token: str | None) -> tuple[dict, dict]:
    headers= build_headers(token)
    try:
        response=requests.get(f"https://api.github.com/repos/{owner}/{repo}", headers=headers, timeout=5)
        if response.status_code==404:
            raise RuntimeError("Bu owner ve repo bilgilerine ait bir sonuç yok.")
           
        elif response.status_code==403 or response.status_code==429:
            if response.headers.get("X-RateLimit-Remaining") is not None and int(response.headers.get("X-RateLimit-Remaining")) <= 0:
                raise RuntimeError("Rate limit değeri sıfır")
            else:
                raise RuntimeError("Rate limit aşılmış veya erişim izni reddedilmiş olabilir")
        response.raise_for_status()
        return response.json(),dict(response.headers)

    except requests.exceptions.HTTPError as err:
        raise RuntimeError(f"HTTP Hatası: {err}") from err
    except requests.exceptions.RequestException as err:
        raise RuntimeError(f"Ağ ve bağlantı hatası: {err}") from err
    except ValueError as err:
        raise RuntimeError(f"Sunucudan geçerli bir JSON cevabı alınamadı.") from err
    
def format_reset_time(unix_timestamp: str | None) -> str:
    if unix_timestamp is None:
        return "Bilinmiyor"
    utc = datetime.fromtimestamp(float(unix_timestamp), tz=timezone.utc)
    return utc.strftime("%Y-%m-%d, %H:%M:%S")

def print_repository_report(data: dict, response_headers: dict) -> None:
    print(f'Depo adı: {data.get("full_name")}')
    print(f'Açıklama: {data.get("description") or "Belirtilmemiş"}')
    print(f'Varsayılan branch: {data.get("default_branch")}')
    print(f'Ana programlama dili: {data.get("language") or "Belirtilmemiş"}')
    print(f'Yıldız sayısı: {data.get("stargazers_count")}')
    print(f'Fork sayısı: {data.get("forks")}')
    print(f'Açık issue sayısı: {data.get("open_issues")}')

    license_data = data.get("license")
    license_name = license_data.get("name") if isinstance(license_data, dict) else None
    print(f'Lisans adı: {license_name}' if license_name else "Lisans adı: Belirtilmemiş")

    print(f'Son güncelleme zamanı: {data.get("pushed_at")}')
    print(f'Kalan istek hakkı: {response_headers.get("X-RateLimit-Remaining")}')
    print(f'Yenilenme zamanı: {format_reset_time(response_headers.get("X-RateLimit-Reset"))}')

def main():
    load_dotenv()
    if len(sys.argv)<3:
        print("Doğru kullanım: python 02_github_repo_report.py <owner> <repo>")
        return
    owner = sys.argv[1]
    repo=sys.argv[2]
    
    try:
        token=os.getenv("GITHUB_TOKEN")
        data, response_headers= fetch_repository(owner,repo,token)
        print_repository_report(data, response_headers)
    except RuntimeError as err:
        print(f"{err}")

if __name__ == "__main__": main()