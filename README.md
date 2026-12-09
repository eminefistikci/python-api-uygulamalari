# Python ile REST API Uygulamaları

Bu projede `requests`, `pydantic` ve `python-dotenv` kullanarak farklı REST API servislerine HTTP istekleri gönderen, gelen yanıtları doğrulayan ve hata durumlarını yöneten beş istemci uygulaması geliştirilmiştir.

## Kurulum

Sanal ortamı oluşturup gerekli paketleri yükleyin:

```bash
python -m venv .venv
source .venv/bin/activate  # Windows PowerShell için: .venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
```

API anahtarı gerektiren uygulamalar için `.env.example` dosyasını `.env` adıyla kopyalayıp kendi anahtarlarınızı tanımlayın.

---

## 1. Postman Echo İstemcisi (`01_echo_client.py`)

Gönderilen `GET` ve `POST` isteklerinin sunucu tarafında nasıl karşılandığını (query parametreleri, özel header ve JSON gövdesi) gözlemleyen istemci uygulamasıdır.

- **Resmî Dokümantasyon:** [Postman Echo API](https://learning.postman.com/docs/developer/echo-api/)
- **HTTP Metotları ve Endpoint'ler:**
  - `GET https://postman-echo.com/get`
  - `POST https://postman-echo.com/post`
- **Parametre, Header ve Body:**
  - **GET Query Parametreleri:** `city` (`"Ankara Gölbaşı"`), `year` (`2026`)
  - **GET Özel Header:** `X-Student-Name: Emine`
  - **POST JSON Body:** `{"student": "Emine", "year": 2026, "active": true}`
- **Beklenen Başarılı Status Code:** `200 OK`
- **Ele Alınan Hata Durumları:** Ağ, zaman aşımı (`timeout=5`) ve HTTP durum hataları `requests.exceptions.RequestException` üzerinden; bozuk JSON yanıtları ise `ValueError` üzerinden yakalanır.
- **`data=` ve `json=` Farkı:** `data=` veriyi form-encoded (`application/x-www-form-urlencoded`) veya ham metin/bayt olarak gönderirken, `json=` Python sözlüğünü otomatik JSON formatına çevirip isteğe `Content-Type: application/json` başlığını ekler.

### Örnek Çalıştırma ve Çıktı

```bash
python 01_echo_client.py
```

```text
The result of GET request
HTTP method: GET
Status code: 200
Query parameters: {'city': 'Ankara Gölbaşı', 'year': '2026'}
Custom Header: Emine


The result of POST request
HTTP method: POST
Status code: 200
Query parameters: {}
Custom Header: None
Json body: {'student': 'Emine', 'year': 2026, 'active': True}
```

---

## 2. GitHub Depo Raporu (`02_github_repo_report.py`)

Komut satırından alınan kullanıcı/organizasyon (`owner`) ve depo (`repo`) bilgisiyle GitHub REST API'den depo özetini ve rate-limit durumunu raporlayan istemcidir.

- **Resmî Dokümantasyon:** [GitHub REST API — Get a repository](https://docs.github.com/en/rest/repos/repos#get-a-repository)
- **HTTP Metodu ve Endpoint:** `GET https://api.github.com/repos/{owner}/{repo}`
- **Path Parametreleri ve Header'lar:**
  - **Path Parametreleri:** `owner`, `repo`
  - **Header'lar:** `Accept: application/vnd.github+json`, `X-GitHub-Api-Version: 2026-03-10` ve `.env` içinde tanımlıysa `Authorization: Bearer <token>`
- **Beklenen Başarılı Status Code:** `200 OK`
- **Ele Alınan Hata Durumları:** Eksik komut satırı argümanı, `404` (owner/repo bulunamadı), `403` ve `429` (`X-RateLimit-Remaining` kontrolü ile rate limit aşımı veya erişim reddi), diğer HTTP hataları (`HTTPError`), ağ/zaman aşımı hataları (`RequestException`, `timeout=5`) ve bozuk JSON yanıtları (`ValueError`).

### Örnek Çalıştırma ve Çıktı

```bash
python 02_github_repo_report.py python cpython
```

```text
Depo adı: python/cpython
Açıklama: The Python programming language
Varsayılan branch: main
Ana programlama dili: Python
Yıldız sayısı: 78068
Fork sayısı: 36537
Açık issue sayısı: 9336
Lisans adı: Other
Son güncelleme zamanı: 2026-12-09T11:22:43Z
Kalan istek hakkı: 59
Yenilenme zamanı: 2026-12-09, 12:35:15
```

---

## 3. NASA Asteroid Raporu (`03_nasa_asteroid_report.py`)

Belirtilen başlangıç ve bitiş tarihleri arasındaki Dünya'ya yakın gök cisimlerini (NEO) NASA Asteroids NeoWs API üzerinden özetleyen uygulamadır.

- **Resmî Dokümantasyon:** [NASA Open APIs — Asteroids NeoWs](https://api.nasa.gov/)
- **HTTP Metodu ve Endpoint:** `GET https://api.nasa.gov/neo/rest/v1/feed`
- **Query Parametreleri:** `start_date`, `end_date`, `api_key` (ortam değişkeni `NASA_API_KEY` üzerinden okunur)
- **Beklenen Başarılı Status Code:** `200 OK`
- **Ele Alınan Hata Durumları:** Eksik komut satırı argümanı, geçersiz ISO tarih formatı, başlangıç tarihinin bitişten sonra olması veya tarih aralığının 7 günü aşması (HTTP isteği atılmadan reddedilir), eksik `NASA_API_KEY`, `401` (kimlik doğrulama hatası), `403` (erişim reddi), `429` (limit aşımı), ağ/zaman aşımı hataları (`RequestException`, `timeout=5`) ve bozuk JSON verisi (`ValueError`).
- **Yaklaşım Kaydı Seçimi:** Bir asteroidin `close_approach_data` listesinde birden fazla yakın geçiş kaydı bulunabildiğinden, tüm kayıtlar taranarak Dünya'ya kaçırma mesafesi (`miss_distance.kilometers`) en küçük olan yaklaşım rapora dahil edilir.

### Örnek Çalıştırma ve Çıktı

```bash
python 03_nasa_asteroid_report.py 2026-10-01 2026-10-03
```

```text
asteroid_count:13
potentially_hazardous_asteroid:0
max_estimated_diameter:0.7551617405
max_estimated_diameter_name:499496 (2010 MR87)
closest_asteroid_data:{'closest_asteroid_distance': 9705469.120194554, 'closest_asteroid_date': '2026-Oct-02 01:49', 'closest_asteroid_name': '(2013 HO11)'}
date_range:2026-10-01 - 2026-10-03
Ratelimit Remaining: 1999
Ratelimit Limit: 2000
```

---

## 4. Koordinata Göre Güncel Hava Durumu (`04_current_weather.py`)

Komut satırından verilen enlem ve boylam bilgilerine göre OpenWeather Current Weather API'den güncel hava durumunu çekip Türkçe özetleyen uygulamadır.

- **Resmî Dokümantasyon:** [OpenWeather — Current weather data](https://openweathermap.org/current)
- **HTTP Metodu ve Endpoint:** `GET https://api.openweathermap.org/data/2.5/weather`
- **Query Parametreleri:** `lat`, `lon`, `appid` (ortam değişkeni `OPENWEATHER_API_KEY` üzerinden okunur), `units=metric`, `lang=tr`
- **Beklenen Başarılı Status Code:** `200 OK`
- **Ele Alınan Hata Durumları:** Geçersiz koordinat aralığı (`lat` için `-90..90`, `lon` için `-180..180` dışı değerler istek gönderilmeden reddedilir), eksik `OPENWEATHER_API_KEY`, `401` (anahtar eksik, hatalı veya henüz aktifleşmemiş), `429` (istek sınırı aşımı), zaman aşımı (`Timeout`, `timeout=5`), bağlantı hatası (`ConnectionError`), diğer ağ/HTTP hataları (`RequestException`) ve bozuk JSON yanıtı (`ValueError`).

### Örnek Çalıştırma ve Çıktı

```bash
python 04_current_weather.py --lat 41.0082 --lon 28.9784
```

```text
konum: Karaköy
açıklama: parçalı az bulutlu
sıcaklık: 8.09
hissedilen sıcaklık: 5.36
nem: 54
basınç: 1020
rüzgar hızı: 4.63
1 saat yağmur: Yağış bilgisi yok.
```

---

## 5. Çok Şehirli Hava Durumu Karşılaştırıcısı (`05_weather_comparator.py`)

`cities.json` dosyasındaki şehirleri Pydantic ile doğrulayıp tekilleştiren, önce Geocoding API ile koordinatları bulup ardından Current Weather API ile hava durumunu çeken ve sonuçları sıcaklığa göre sıralayarak JSON raporu üreten uygulamadır.

- **Resmî Dokümantasyon:**
  - [OpenWeather — Geocoding API](https://openweathermap.org/api/geocoding-api)
  - [OpenWeather — Current weather data](https://openweathermap.org/current)
- **HTTP Metodu ve Endpoint'ler:**
  - `GET https://api.openweathermap.org/geo/1.0/direct`
  - `GET https://api.openweathermap.org/data/2.5/weather`
- **Query Parametreleri ve Header'lar:**
  - **Geocoding Query Parametreleri:** `q` (`"{city},{country}"`), `limit=1`, `appid`
  - **Current Weather Query Parametreleri:** `lat`, `lon`, `units=metric`, `lang=tr`, `appid`
  - **Session Header'ları:** `Accept: application/json`, `User-Agent: weather-comparator`
- **Beklenen Başarılı Status Code:** `200 OK`
- **`Coordinates` Model Seçimi:** Koordinatlar yalnızca değişmez iki ondalık sayı (`lat`, `lon`) taşıdığı ve ek alan doğrulaması gerektirmediği için hafif ve okunaklı bir `NamedTuple` yapısı tercih edilmiştir.
- **Ele Alınan Hata Durumları:** Geçersiz API anahtarı (`401`) ve istek limiti aşımı (`429`) `PermissionError` ile işlemi durdururken; bulunamayan şehirler, `500` sunucu hataları, zaman aşımı (`Timeout`), bağlantı hataları (`ConnectionError`), HTTP hataları (`HTTPError`) ve bozuk JSON yanıtları (`ValueError`) şehir bazında izole edilerek `errors` listesine kaydedilir ve kalan şehirler işlenmeye devam eder.

### Örnek Çalıştırma ve Çıktı

```bash
python 05_weather_comparator.py --input cities.json --output weather_report.json --min-temp 5
```

```text
Şehir:  Antalya
Ülke:  TR
Sıcaklık:  12.03
Hissedilen sıcaklık:  9.97
Açıklama:  açık
Nem:  26.0
Şemsiye gerekmiyor


Şehir:  İzmir
Ülke:  TR
Sıcaklık:  10.53
Hissedilen sıcaklık:  8.81
Açıklama:  parçalı az bulutlu
Nem:  45.0
Şemsiye gerekmiyor


Şehir:  İstanbul
Ülke:  TR
Sıcaklık:  7.96
Hissedilen sıcaklık:  4.98
Açıklama:  parçalı az bulutlu
Nem:  56.0
Şemsiye gerekmiyor


Hatalar:  [{'city': 'Karabukk', 'country': 'TR', 'error': 'Şehir bulunamadı.'}]
```