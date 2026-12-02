"""Bootstraps a fresh Dremio instance for the pipeline. Safe to re-run.

1. Creates the first admin user (only possible on a brand-new instance).
2. Logs in and gets an API token.
3. Creates the S3 source pointing at RustFS, if missing.
4. Creates the space where dbt publishes its views, if missing.

Uses only the standard library so it runs on a plain python image.
"""

import json
import os
import sys
import time
import urllib.error
import urllib.request

DREMIO_URL = os.environ.get("DREMIO_URL", "http://dremio:9047")
DREMIO_USER = os.environ["DREMIO_USER"]
DREMIO_PASSWORD = os.environ["DREMIO_PASSWORD"]
SOURCE_NAME = os.environ.get("DREMIO_SOURCE_NAME", "lake")
SPACE_NAME = os.environ.get("DREMIO_SPACE", "analytics")
STORAGE_ENDPOINT = os.environ.get("STORAGE_ENDPOINT", "rustfs:9000")
STORAGE_ACCESS_KEY = os.environ["STORAGE_ACCESS_KEY"]
STORAGE_SECRET_KEY = os.environ["STORAGE_SECRET_KEY"]
STORAGE_BUCKETS = [b for b in os.environ.get("STORAGE_BUCKETS", "raw,curated").split(",") if b]

WAIT_TIMEOUT_SECONDS = 300


def request(method, path, body=None, token=None):
    """Sends a JSON request to Dremio and returns (status, parsed body)."""
    data = json.dumps(body).encode() if body is not None else None
    req = urllib.request.Request(f"{DREMIO_URL}{path}", data=data, method=method)
    req.add_header("Content-Type", "application/json")
    if token:
        req.add_header("Authorization", f"_dremio{token}")
    try:
        with urllib.request.urlopen(req, timeout=30) as resp:
            payload = resp.read()
            return resp.status, json.loads(payload) if payload else None
    except urllib.error.HTTPError as err:
        payload = err.read()
        try:
            return err.code, json.loads(payload)
        except ValueError:
            return err.code, payload.decode(errors="replace")


def wait_for_dremio():
    deadline = time.time() + WAIT_TIMEOUT_SECONDS
    while time.time() < deadline:
        try:
            status, _ = request("GET", "/apiv2/server_status")
            if status == 200:
                return
        except urllib.error.URLError:
            pass
        time.sleep(5)
    sys.exit("Dremio did not become ready in time")


def create_first_user():
    body = {
        "userName": DREMIO_USER,
        "firstName": "Pipeline",
        "lastName": "Admin",
        "email": f"{DREMIO_USER}@example.com",
        "createdAt": int(time.time() * 1000),
        "password": DREMIO_PASSWORD,
    }
    status, payload = request("PUT", "/apiv2/bootstrap/firstuser", body)
    if status == 200:
        print(f"Created admin user '{DREMIO_USER}'")
    else:
        # Dremio refuses once any user exists; logging in below confirms the credentials.
        print(f"First-user bootstrap skipped ({status}): {payload}")


def login():
    status, payload = request(
        "POST", "/apiv2/login", {"userName": DREMIO_USER, "password": DREMIO_PASSWORD}
    )
    if status != 200:
        sys.exit(f"Login failed ({status}): {payload}")
    return payload["token"]


def catalog_entry_exists(token, name):
    status, _ = request("GET", f"/api/v3/catalog/by-path/{name}", token=token)
    return status == 200


def s3_source_definition():
    return {
        "entityType": "source",
        "name": SOURCE_NAME,
        "type": "S3",
        "config": {
            "credentialType": "ACCESS_KEY",
            "accessKey": STORAGE_ACCESS_KEY,
            "accessSecret": STORAGE_SECRET_KEY,
            "secure": False,
            "compatibilityMode": True,
            "rootPath": "/",
            "whitelistedBuckets": STORAGE_BUCKETS,
            "defaultCtasFormat": "ICEBERG",
            "propertyList": [
                {"name": "fs.s3a.endpoint", "value": STORAGE_ENDPOINT},
                {"name": "fs.s3a.path.style.access", "value": "true"},
                {"name": "dremio.s3.compat", "value": "true"},
            ],
        },
        "metadataPolicy": {
            "authTTLMs": 86400000,
            "namesRefreshMs": 60000,
            "datasetRefreshAfterMs": 60000,
            "datasetExpireAfterMs": 180000,
            "datasetUpdateMode": "PREFETCH_QUERIED",
            "deleteUnavailableDatasets": True,
            "autoPromoteDatasets": True,
        },
    }


def ensure_source(token):
    if catalog_entry_exists(token, SOURCE_NAME):
        print(f"Source '{SOURCE_NAME}' already exists")
        return
    status, payload = request("POST", "/api/v3/catalog", s3_source_definition(), token)
    if status != 200:
        sys.exit(f"Creating source '{SOURCE_NAME}' failed ({status}): {payload}")
    print(f"Created S3 source '{SOURCE_NAME}' for buckets {STORAGE_BUCKETS}")


def ensure_space(token):
    if catalog_entry_exists(token, SPACE_NAME):
        print(f"Space '{SPACE_NAME}' already exists")
        return
    status, payload = request(
        "POST", "/api/v3/catalog", {"entityType": "space", "name": SPACE_NAME}, token
    )
    if status != 200:
        sys.exit(f"Creating space '{SPACE_NAME}' failed ({status}): {payload}")
    print(f"Created space '{SPACE_NAME}'")


def main():
    wait_for_dremio()
    create_first_user()
    token = login()
    ensure_source(token)
    ensure_space(token)
    print("Dremio bootstrap finished")


if __name__ == "__main__":
    main()
