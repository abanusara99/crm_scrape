import requests

from config import CRM_TOKEN, CRM_URL

HEADERS = {
    "Authorization": f"Bearer {CRM_TOKEN}",
    "Accept": "application/json",
}
TIMEOUT = 15


def list_accounts():
    """Return all CRM accounts as a list of dicts. Read only."""
    resp = requests.get(f"{CRM_URL}/accounts", headers=HEADERS, timeout=TIMEOUT)
    resp.raise_for_status()
    data = resp.json()

    # Some APIs wrap the list in an object. Handle the common cases.
    if isinstance(data, dict):
        for key in ("data", "items", "accounts", "results"):
            if isinstance(data.get(key), list):
                return data[key]
        raise RuntimeError(f"Unexpected response shape. Keys: {list(data.keys())}")
    if isinstance(data, list):
        return data
    raise RuntimeError("Unexpected response type from /accounts")