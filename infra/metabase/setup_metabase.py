"""Sets up Metabase for the pipeline. Safe to re-run.

1. Creates the admin user on a fresh instance, or logs in if it already exists.
2. Connects the serving Postgres database (only the marts schema is synced).
3. Creates a starter dashboard from native SQL questions over the marts, kept in
   their own collection so re-runs never touch other content.

Uses only the standard library so it runs on a plain python image.
"""

import json
import os
import sys
import time
import urllib.error
import urllib.request

METABASE_URL = os.environ.get("METABASE_URL", "http://metabase:3000")
ADMIN_EMAIL = os.environ["MB_ADMIN_EMAIL"]
ADMIN_PASSWORD = os.environ["MB_ADMIN_PASSWORD"]
DATABASE_NAME = "Warehouse"
COLLECTION_NAME = "Company example"
DASHBOARD_NAME = "Company overview"
SCHEMA = os.environ.get("WAREHOUSE_SCHEMA", "marts")

WAIT_TIMEOUT_SECONDS = 600

# (name, display, SQL, visualization settings, dashboard position: row, col, width, height)
CARDS = [
    (
        "Completed revenue",
        "scalar",
        f"SELECT sum(total_amount) AS revenue FROM {SCHEMA}.fct_order_lines "
        "WHERE order_status = 'Completed'",
        {},
        (0, 0, 6, 4),
    ),
    (
        "Completed orders",
        "scalar",
        f"SELECT count(DISTINCT order_id) AS orders FROM {SCHEMA}.fct_order_lines "
        "WHERE order_status = 'Completed'",
        {},
        (0, 6, 6, 4),
    ),
    (
        "Deal win rate",
        "scalar",
        f"SELECT round(100.0 * avg(CASE WHEN is_won THEN 1 ELSE 0 END), 1) AS win_rate_pct "
        f"FROM {SCHEMA}.fct_crm_deals WHERE is_closed",
        {"column_settings": {'["name","win_rate_pct"]': {"suffix": "%"}}},
        (0, 12, 6, 4),
    ),
    (
        "Clients",
        "scalar",
        f"SELECT count(*) AS clients FROM {SCHEMA}.dim_clients",
        {},
        (0, 18, 6, 4),
    ),
    (
        "Monthly completed revenue",
        "line",
        f"SELECT date_trunc('month', order_date)::date AS month, sum(total_amount) AS revenue "
        f"FROM {SCHEMA}.fct_order_lines WHERE order_status = 'Completed' "
        "GROUP BY 1 ORDER BY 1",
        {"graph.dimensions": ["month"], "graph.metrics": ["revenue"]},
        (4, 0, 24, 7),
    ),
    (
        "Revenue by product category",
        "bar",
        f"SELECT product_category, sum(total_amount) AS revenue FROM {SCHEMA}.fct_order_lines "
        "WHERE order_status = 'Completed' GROUP BY 1 ORDER BY 2 DESC",
        {"graph.dimensions": ["product_category"], "graph.metrics": ["revenue"]},
        (11, 0, 12, 7),
    ),
    (
        "Clients by type",
        "pie",
        f"SELECT client_type_label, count(*) AS clients FROM {SCHEMA}.dim_clients GROUP BY 1",
        {"pie.dimension": "client_type_label", "pie.metric": "clients"},
        (11, 12, 12, 7),
    ),
    (
        "Deals by pipeline stage",
        "bar",
        f"SELECT pipeline_stage, count(*) AS deals FROM {SCHEMA}.fct_crm_deals "
        "GROUP BY 1 ORDER BY 2 DESC",
        {"graph.dimensions": ["pipeline_stage"], "graph.metrics": ["deals"]},
        (18, 0, 12, 7),
    ),
    (
        "Won deal value by lead source",
        "bar",
        f"SELECT lead_source, sum(estimated_value) AS won_value FROM {SCHEMA}.fct_crm_deals "
        "WHERE is_won GROUP BY 1 ORDER BY 2 DESC",
        {"graph.dimensions": ["lead_source"], "graph.metrics": ["won_value"]},
        (18, 12, 12, 7),
    ),
]


def request(method, path, body=None, session=None):
    """Sends a JSON request to Metabase and returns (status, parsed body)."""
    data = json.dumps(body).encode() if body is not None else None
    req = urllib.request.Request(f"{METABASE_URL}{path}", data=data, method=method)
    req.add_header("Content-Type", "application/json")
    if session:
        req.add_header("X-Metabase-Session", session)
    try:
        with urllib.request.urlopen(req, timeout=60) as resp:
            payload = resp.read()
            return resp.status, json.loads(payload) if payload else None
    except urllib.error.HTTPError as err:
        payload = err.read()
        try:
            return err.code, json.loads(payload)
        except ValueError:
            return err.code, payload.decode(errors="replace")


def expect(status, payload, action):
    if status not in (200, 202):
        sys.exit(f"{action} failed ({status}): {payload}")
    return payload


def wait_for_metabase():
    deadline = time.time() + WAIT_TIMEOUT_SECONDS
    while time.time() < deadline:
        try:
            status, payload = request("GET", "/api/health")
            if status == 200 and payload.get("status") == "ok":
                return
        except (urllib.error.URLError, ConnectionError):
            pass
        time.sleep(5)
    sys.exit("Metabase did not become ready in time")


def create_admin(setup_token):
    body = {
        "token": setup_token,
        "user": {
            "first_name": "Pipeline",
            "last_name": "Admin",
            "email": ADMIN_EMAIL,
            "password": ADMIN_PASSWORD,
            "site_name": "Company example",
        },
        "prefs": {"site_name": "Company example", "allow_tracking": False},
    }
    payload = expect(*request("POST", "/api/setup", body), "Creating the admin user")
    print(f"Created admin user {ADMIN_EMAIL}")
    return payload["id"]


def login():
    body = {"username": ADMIN_EMAIL, "password": ADMIN_PASSWORD}
    return expect(*request("POST", "/api/session", body), "Logging in")["id"]


def get_session():
    properties = expect(*request("GET", "/api/session/properties"), "Reading setup state")
    if properties.get("has-user-setup"):
        return login()
    return create_admin(properties["setup-token"])


def warehouse_details():
    return {
        "host": os.environ.get("WAREHOUSE_HOST", "postgres"),
        "port": int(os.environ.get("WAREHOUSE_PORT", "5432")),
        "dbname": os.environ["WAREHOUSE_DB"],
        "user": os.environ["WAREHOUSE_USER"],
        "password": os.environ["WAREHOUSE_PASSWORD"],
        "schema-filters-type": "inclusion",
        "schema-filters-patterns": SCHEMA,
        "ssl": False,
    }


def ensure_database(session):
    databases = expect(*request("GET", "/api/database", session=session), "Listing databases")
    for database in databases["data"]:
        if database["name"] == DATABASE_NAME:
            print(f"Database '{DATABASE_NAME}' already connected")
            return database["id"]
    body = {"engine": "postgres", "name": DATABASE_NAME, "details": warehouse_details()}
    database = expect(*request("POST", "/api/database", body, session), "Connecting the warehouse")
    print(f"Connected database '{DATABASE_NAME}'")
    return database["id"]


def ensure_collection(session):
    collections = expect(*request("GET", "/api/collection", session=session), "Listing collections")
    for collection in collections:
        if collection.get("name") == COLLECTION_NAME and not collection.get("archived"):
            return collection["id"]
    collection = expect(
        *request("POST", "/api/collection", {"name": COLLECTION_NAME}, session),
        "Creating the collection",
    )
    print(f"Created collection '{COLLECTION_NAME}'")
    return collection["id"]


def collection_items(session, collection_id, model):
    path = f"/api/collection/{collection_id}/items?models={model}"
    items = expect(*request("GET", path, session=session), f"Listing {model}s")
    return {item["name"]: item["id"] for item in items["data"]}


def create_card(session, database_id, collection_id, name, display, sql, settings):
    body = {
        "name": name,
        "display": display,
        "collection_id": collection_id,
        "visualization_settings": settings,
        "dataset_query": {"type": "native", "native": {"query": sql}, "database": database_id},
    }
    card = expect(*request("POST", "/api/card", body, session), f"Creating question '{name}'")
    print(f"Created question '{name}'")
    return card["id"]


def ensure_cards(session, database_id, collection_id):
    cards = collection_items(session, collection_id, "card")
    for name, display, sql, settings, _ in CARDS:
        if name not in cards:
            cards[name] = create_card(
                session, database_id, collection_id, name, display, sql, settings
            )
    return cards


def dashboard_cards(card_ids):
    layout = []
    for index, (name, _, _, _, (row, col, width, height)) in enumerate(CARDS, start=1):
        layout.append(
            {
                "id": -index,
                "card_id": card_ids[name],
                "row": row,
                "col": col,
                "size_x": width,
                "size_y": height,
                "parameter_mappings": [],
                "visualization_settings": {},
            }
        )
    return layout


def ensure_dashboard(session, collection_id, card_ids):
    if DASHBOARD_NAME in collection_items(session, collection_id, "dashboard"):
        print(f"Dashboard '{DASHBOARD_NAME}' already exists")
        return
    body = {"name": DASHBOARD_NAME, "collection_id": collection_id}
    dashboard = expect(
        *request("POST", "/api/dashboard", body, session),
        "Creating the dashboard",
    )
    body = {"dashcards": dashboard_cards(card_ids)}
    expect(
        *request("PUT", f"/api/dashboard/{dashboard['id']}", body, session),
        "Adding questions to the dashboard",
    )
    print(f"Created dashboard '{DASHBOARD_NAME}'")


def main():
    wait_for_metabase()
    session = get_session()
    database_id = ensure_database(session)
    collection_id = ensure_collection(session)
    card_ids = ensure_cards(session, database_id, collection_id)
    ensure_dashboard(session, collection_id, card_ids)
    print("Metabase setup finished")


if __name__ == "__main__":
    main()
