import requests
import pydantic

ConnectionModel = pydantic.create_model(
    "ConnectionModel",
    url=(str, ...),
    username=(str, ...),
    password=(str, ...),
    refresh_token=(str, None),
    refresh_token_expiration=(str, None),
    access_token=(str, None),
    access_token_expiration=(str, None)
)

class ForcepointConnectionBase:
    def __init__(self, connection_model: ConnectionModel): # type: ignore
        self.url = connection_model.url
        self.username = connection_model.username
        self.password = connection_model.password
        self.refresh_token = connection_model.refresh_token
        self.refresh_token_expiration = connection_model.refresh_token_expiration
        self.access_token = connection_model.access_token
        self.access_token_expiration = connection_model.access_token_expiration



    def connect(self):
        if self.username is None or self.password is None:
            raise ValueError("Username and password must be provided for connection.")
        return self.get_access_token()


    def get_refresh_token(self):
        if self.refresh_token is not None and not self.check_token_expiration(self.refresh_token_expiration):
            return self.refresh_token
        
        if self.username is None or self.password is None:
            raise ValueError("Username and password must be provided to get refresh token.")

        uri = "/dlp/rest/v1/auth/refresh-token"
        headers = {
            "username": self.username,
            "password": self.password
        }
        
        response = requests.post(self.url + uri, headers=headers, verify=False)
        if response.status_code != 200:
            raise Exception(f"Failed to refresh token: {response.status_code} - {response.text}")
        
        self.refresh_token = response.json().get("refresh_token")
        self.refresh_token_expiration = self.calculate_token_expiration(response.json().get("refresh_token_expires_in"))
        self.access_token = response.json().get("access_token")
        self.access_token_expiration = self.calculate_token_expiration(response.json().get("access_token_expires_in"))

        return self.refresh_token


    def get_access_token(self):
        if self.access_token is not None and not self.check_token_expiration(self.access_token_expiration):
            return self.access_token
        
        try:
            if self.refresh_token is None:
                self.refresh_token = self.get_refresh_token()
        except Exception as e:
            raise Exception(f"Error occurred while refreshing token: {e}")

        uri = "/dlp/rest/v1/auth/access-token"
        headers = {
            "refresh-token": f"Bearer {self.refresh_token}"
        }
        
        response = requests.post(self.url + uri, headers=headers, verify=False)
        if response.status_code != 200:
            raise Exception(f"Failed to get access token: {response.status_code} - {response.text}")
        
        self.access_token = response.json().get("access_token")
        self.access_token_expiration = self.calculate_token_expiration(response.json().get("access_token_expires_in"))
        return self.access_token


    def calculate_token_expiration(self, expiration_time):
        # Assuming expiration_time is in seconds
        from datetime import datetime, timedelta
        return datetime.now() + timedelta(seconds=expiration_time)
    

    def check_token_expiration(self, token_expiration) -> bool:
        from datetime import datetime
        if token_expiration is None:
            return True
        return datetime.now() >= token_expiration
        
    
