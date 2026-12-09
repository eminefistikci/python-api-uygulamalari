import requests

def send_get(params:dict[str,str])->dict:
    headers={"X-Student-Name": "Emine"}
    try:
        response=requests.get("https://postman-echo.com/get", params=params,headers=headers, timeout=5)
        response.raise_for_status()
        result = response.json()
        result["status_code"] = response.status_code
        return result
    except requests.exceptions.RequestException as err:
        raise RuntimeError(f"{err}") from err
    except ValueError as err:
        raise RuntimeError(f"{err}") from err

def send_post(payload:dict)->dict:
    try:
        response= requests.post("https://postman-echo.com/post", json=payload, timeout=5)
        response.raise_for_status()
        result = response.json()
        result["status_code"] = response.status_code
        return result
    except requests.exceptions.RequestException as err:
        raise RuntimeError(f"{err}") from err
    except ValueError as err:
        raise RuntimeError(f"{err}") from err


def print_echo_result(title:str, data:dict)->None:
    headers= data.get("headers", {})
    print(f"{title}")
    print(f"HTTP method: {"POST" if data.get("json") is not None else "GET"}")
    print(f"Status code: {data["status_code"]}")
    print(f"Query parameters: {data["args"]}")
    print(f"Custom Header: {headers.get("x-student-name",None)}")

    if data.get("json") is not None:
        print(f"Json body: {data["json"]}")


def main()->None:
    params = {"city": "Ankara Gölbaşı", "year": 2026}
    payload={"student": "Emine", "year": 2026, "active": True}
    try:
        data=send_get(params)
        print_echo_result("The result of GET request", data)
        print("\n\n")
    except RuntimeError as err:
        print(f"Error: {err}")

    try:
        data=send_post(payload)
        print_echo_result("The result of POST request", data)
    except RuntimeError as err:
        print(f"Error: {err}")


if __name__=="__main__": main()
