import requests

BASE_URL = "http://localhost:8000"  # adapte selon ton backend


def test_ping():
    r = requests.get(f"{BASE_URL}/ping")
    print("GET /ping:", r.status_code)


def test_invalid_input():
    r = requests.post(f"{BASE_URL}/message", json={"text": 123})
    print("POST /message invalid:", r.status_code)


if __name__ == "__main__":
    print(" Running basic endpoint smoke tests...\n")
    test_ping()
    test_invalid_input()
