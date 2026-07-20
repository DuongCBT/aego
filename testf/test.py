import requests

url = "https://172.16.20.33:9443/dlp/rest/v1/auth/refresh-token"

headers = {
    "username": "aego",
    "password": "password_here"
}

response = requests.post(url, headers=headers, verify=False)

print(response.status_code)
print(response.json())