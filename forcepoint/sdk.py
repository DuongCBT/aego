import requests
from typing import Literal, Optional

from connection import ForcepointConnectionBase, ConnectionModel

PolicyType = Literal["DLP", "DISCOVERY"]
ExceptionPolicyType = Literal["dlp", "discovery"]


class ForcepointAPIError(Exception):
    """Raised when a Forcepoint DLP REST API call returns a non-200 status code."""

    def __init__(self, endpoint: str, status_code: int, response_text: str):
        self.endpoint = endpoint
        self.status_code = status_code
        self.response_text = response_text
        super().__init__(f"Forcepoint API request to '{endpoint}' failed: {status_code} - {response_text}")


class ForcepointSDK:
    """Thin client for the Forcepoint DLP Policy Management REST API (v9.0).
    """

    BASE_URI = "/dlp/rest/v1"

    def __init__(self, url: str, username: str, password: str):
        self.connection_model = ConnectionModel(
            url=url,
            username=username,
            password=password,
        )
        self.connection = ForcepointConnectionBase(self.connection_model)

    # ---- internal helpers -------------------------------------------------

    def _headers(self) -> dict:
        access_token = self.connection.get_access_token()
        return {"Authorization": f"Bearer {access_token}"}

    def _request(
        self,
        method: str,
        uri: str,
        params: Optional[dict] = None,
        json_body: Optional[dict] = None,
    ):
        response = requests.request(
            method,
            self.connection.url + uri,
            headers=self._headers(),
            params=params,
            json=json_body,
            verify=False,
        )
        if response.status_code != 200:
            raise ForcepointAPIError(uri, response.status_code, response.text)
        return response.json() if response.content else None

    # ---- GET: Get Policy APIs ---------------------------------------------

    def get_enabled_policy_names(self, policy_type: PolicyType = "DLP") -> dict:
        """GET /policy/enabled-names - policy names enabled in Manage DLP/Discovery Policies."""
        return self._request(
            "GET", f"{self.BASE_URI}/policy/enabled-names", params={"type": policy_type}
        )

    def get_policy_rules(self, policy_name: str) -> dict:
        """GET /policy/rules - rules and classifiers configured for a policy."""
        return self._request(
            "GET", f"{self.BASE_URI}/policy/rules", params={"policyName": policy_name}
        )

    def get_rule_severity_action(self, policy_name: str) -> dict:
        """GET /policy/rules/severity-action - severity level and action plan per rule."""
        return self._request(
            "GET",
            f"{self.BASE_URI}/policy/rules/severity-action",
            params={"policyName": policy_name},
        )

    def get_rule_source_destination(self, policy_name: str) -> dict:
        """GET /policy/rules/source-destination - source/destination scoping per rule."""
        return self._request(
            "GET",
            f"{self.BASE_URI}/policy/rules/source-destination",
            params={"policyName": policy_name},
        )

    def get_all_rule_exceptions(self, policy_type: ExceptionPolicyType = "dlp") -> dict:
        """GET /policy/rules/exceptions/all - every rule exception for a policy type."""
        return self._request(
            "GET",
            f"{self.BASE_URI}/policy/rules/exceptions/all",
            params={"type": policy_type},
        )

    def get_rule_exception_details(self, policy_type: ExceptionPolicyType, rule_name: str) -> dict:
        """GET /policy/rules/exceptions - exception properties for a single rule."""
        return self._request(
            "GET",
            f"{self.BASE_URI}/policy/rules/exceptions",
            params={"type": policy_type, "ruleName": rule_name},
        )

    # ---- POST: Create and Update Policy APIs ------------------------------
    # Forcepoint documents these as "fetch with the matching GET, edit, POST
    # back" - each payload is shaped like that endpoint's GET response.
    # A successful response body is empty; only the status code matters.

    def create_policy_rules(self, payload: dict) -> None:
        """POST /policy/rules - create/update rules and classifiers for a policy."""
        self._request("POST", f"{self.BASE_URI}/policy/rules", json_body=payload)

    def update_rule_severity_action(self, payload: dict) -> None:
        """POST /policy/rules/severity-action - set severity level and action plan per rule."""
        self._request("POST", f"{self.BASE_URI}/policy/rules/severity-action", json_body=payload)

    def update_rule_source_destination(self, payload: dict) -> None:
        """POST /policy/rules/source-destination - set source/destination scoping per rule."""
        self._request("POST", f"{self.BASE_URI}/policy/rules/source-destination", json_body=payload)

    def create_rule_exception(self, payload: dict) -> None:
        """POST /policy/rules/exceptions - create/update a rule exception."""
        self._request("POST", f"{self.BASE_URI}/policy/rules/exceptions", json_body=payload)


if __name__ == "__main__":
    import os
    from dotenv import load_dotenv

    load_dotenv()

    forcepoint_sdk = ForcepointSDK(
        url=os.getenv("FORCEPOINT_URL"),
        username=os.getenv("FORCEPOINT_USERNAME"),
        password=os.getenv("FORCEPOINT_PASSWORD"),
    )
    # print(forcepoint_sdk.get_enabled_policy_names())
    # print(forcepoint_sdk.get_policy_rules("Vietnam PII"))
    print(forcepoint_sdk.get_rule_severity_action("Vietnam PII"))
