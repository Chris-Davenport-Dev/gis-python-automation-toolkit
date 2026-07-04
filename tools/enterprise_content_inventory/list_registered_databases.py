#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
List registered enterprise geodatabases (EGDB) on an ArcGIS Server site and
print password-masked connection strings.

Prompts for the admin password at runtime (never stored), masks secrets in all
output, and writes results to console, JSON, CSV, and a log file.

PUBLIC-SAFE EXAMPLE: all server references are samples. Point --server-admin-base
at your own ArcGIS Server admin endpoint, e.g.:
    https://sample-server.example.com:6443/arcgis/admin
"""

import os
import sys
import json
import csv
import logging
import datetime
import re
import argparse
import getpass
import socket
from typing import Dict, Any, List, Optional

import requests

# ============================== CONFIG ==============================

SERVER_ADMIN_USERNAME = "sample_admin"  # replace with your ArcGIS Server admin username

HTTP_TIMEOUT = 30
VERIFY_SSL = False  # accept self-signed certs on internal servers; set True where possible

os.makedirs("logs", exist_ok=True)
os.makedirs("out", exist_ok=True)

LOG_PATH = os.path.join("logs", f"list_dbs_{datetime.datetime.now().strftime('%Y%m%d_%H%M%S')}.log")
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s %(levelname)s %(message)s",
    handlers=[logging.FileHandler(LOG_PATH, encoding="utf-8"), logging.StreamHandler(sys.stdout)],
)

# ======================== LOG SAFETY & UTIL =========================

class SensitiveDataFilter(logging.Filter):
    """Redact passwords, tokens, and auth headers from anything that hits the log."""

    def filter(self, record: logging.LogRecord) -> bool:
        msg = record.getMessage()
        redactions = [
            (r"(?i)(password\s*[:=]\s*)(\S+)", r"\1***"),
            (r"(?i)(pwd\s*=\s*)([^;]+)", r"\1***"),
            (r"(?i)(token\s*[:=]\s*)(\S+)", r"\1***"),
            (r"(?i)(authorization\s*[:=]\s*)(\S+)", r"\1***"),
        ]
        clean = msg
        for pat, repl in redactions:
            clean = re.sub(pat, repl, clean)
        record.msg = clean
        record.args = ()
        return True


for h in logging.getLogger().handlers:
    h.addFilter(SensitiveDataFilter())
logging.getLogger("urllib3").setLevel(logging.WARNING)
logging.getLogger("requests").setLevel(logging.WARNING)


def step(title: str) -> None:
    bar = "=" * max(24, len(title) + 4)
    logging.info("\n%s\n= %s =\n%s", bar, title, bar)


def mask_passwords(conn: str) -> str:
    """Mask PWD/PASSWORD values inside a connection string before display."""
    if not conn:
        return "(none)"
    masked = re.sub(r"(?i)(PWD|PASSWORD)\s*=\s*[^;]+", r"\1=***", conn)
    return masked

# ========================== HTTP HELPERS ============================

def _request_json(method: str, url: str, data: Dict[str, Any], desc: str) -> Dict[str, Any]:
    try:
        if method == "POST":
            r = requests.post(url, data=data, timeout=HTTP_TIMEOUT, verify=VERIFY_SSL)
        else:
            r = requests.get(url, params=data, timeout=HTTP_TIMEOUT, verify=VERIFY_SSL)
    except requests.RequestException as e:
        logging.error("Network error during %s: %s", desc, e)
        return {"_error": str(e)}
    if not (200 <= r.status_code < 300):
        logging.error("HTTP %s during %s: %s", r.status_code, desc, (r.text or "")[:800])
        return {"_http": r.status_code, "_body": (r.text or "")[:800]}
    try:
        j = r.json()
    except Exception:
        logging.error("Non-JSON response during %s: %s", desc, (r.text or "")[:800])
        return {"_nonjson": (r.text or "")[:800]}
    if isinstance(j, dict) and (j.get("status") == "error" or "error" in j):
        logging.error("%s returned error: %s", desc, json.dumps(j, indent=2)[:1200])
    return j

# ======================= ADMIN/TOKEN HELPERS =======================

def generate_server_token(admin_base: str, username: str, password: str, exp_min: int = 60) -> Optional[str]:
    url = f"{admin_base.rstrip('/')}/generateToken"
    payload = {
        "username": username,
        "password": password,
        "client": "requestip",
        "expiration": exp_min,
        "f": "json",
    }
    r = _request_json("POST", url, payload, "Server-admin token")
    tok = r.get("token") if isinstance(r, dict) else None
    if tok:
        logging.info("OK: server-admin token acquired.")
    else:
        logging.error("Failed to acquire server-admin token.")
    return tok


def admin_check(admin_base: str, token: str) -> bool:
    """Confirm the token actually has admin data-store access before proceeding."""
    url = f"{admin_base.rstrip('/')}/data/findItems"
    payload = {"f": "json", "token": token, "parentPath": "/enterpriseDatabases", "types": "egdb"}
    resp = _request_json("GET", url, payload, "admin privilege check (findItems)")
    text = json.dumps(resp).lower()
    if any(k in text for k in ["insufficient privileges", "unauthorized", "\"status\":\"error\""]):
        logging.error("Admin check failed: insufficient privileges.")
        return False
    logging.info("Admin check passed.")
    return True

# ======================== INVENTORY FUNCTIONS ======================

def get_item_detail(admin_base: str, token: str, item_path: str) -> Optional[Dict[str, Any]]:
    clean = re.sub(r"[\r\n\t]", "", item_path or "")
    url = f"{admin_base.rstrip('/')}/data/items{clean}"
    return _request_json("POST", url, {"f": "json", "token": token}, f"item details {clean}")


def list_registered_dbs(admin_base: str, token: str, label: str) -> List[Dict[str, Any]]:
    step(f"{label}: Registered enterprise databases")
    r = _request_json(
        "GET",
        f"{admin_base.rstrip('/')}/data/findItems",
        {"f": "json", "token": token, "parentPath": "/enterpriseDatabases", "types": "egdb"},
        "findItems /enterpriseDatabases egdb",
    )
    items = r.get("items") if isinstance(r, dict) else None
    if not isinstance(items, list):
        logging.error("Unexpected response for findItems; aborting.")
        return []

    if not items:
        logging.info("%s: no enterprise databases found.", label)
        return []

    detailed: List[Dict[str, Any]] = []
    for it in items:
        path = it.get("path")
        det = get_item_detail(admin_base, token, path) or {}
        name = det.get("name") or det.get("label") or path
        info = det.get("info") or {}
        conn_masked = mask_passwords(info.get("connectionString") or "(none)")

        logging.info("%s\n  path: %s\n  connectionString: %s\n", name, path, conn_masked)

        detailed.append({
            "path": det.get("path"),
            "type": det.get("type"),
            "name": name,
            "label": det.get("label"),
            "isManaged": det.get("isManaged"),
            "serverPath": det.get("serverPath"),
            "clientPath": det.get("clientPath"),
            "info.connectionString": conn_masked,
        })
    return detailed


def write_inventory(rows: List[Dict[str, Any]], server_name: str) -> None:
    if not rows:
        return
    json_path = os.path.join("out", f"{server_name}_egdb_inventory.json")
    csv_path = os.path.join("out", f"{server_name}_egdb_inventory.csv")
    with open(json_path, "w", encoding="utf-8") as f:
        json.dump(rows, f, indent=2, ensure_ascii=False)

    fields = ["path", "type", "name", "label", "isManaged", "serverPath", "clientPath", "info.connectionString"]
    with open(csv_path, "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=fields)
        w.writeheader()
        for r in rows:
            w.writerow(r)

    logging.info("Wrote inventory to %s and %s", json_path, csv_path)

# ============================== CLI ================================

def build_arg_parser() -> argparse.ArgumentParser:
    host_default = socket.gethostname()
    p = argparse.ArgumentParser(
        description="List ArcGIS Server registered enterprise databases and masked connection strings."
    )
    p.add_argument("--server", default=host_default,
                   help=f"Logical server/machine name for output labels (default: {host_default})")
    p.add_argument("--server-admin-base",
                   help="ArcGIS Server admin base URL (e.g., https://sample-server.example.com:6443/arcgis/admin)")
    p.add_argument("--expiration-min", type=int, default=60, help="Token expiration in minutes (default: 60)")
    return p

# ============================== MAIN ===============================

def main():
    requests.packages.urllib3.disable_warnings(requests.packages.urllib3.exceptions.InsecureRequestWarning)

    args = build_arg_parser().parse_args()
    server_name = args.server

    admin_base = args.server_admin_base or input(
        f"Server admin base URL for {server_name} [e.g., https://{server_name}:6443/arcgis/admin]: "
    ).strip()
    if not admin_base:
        logging.error("Server admin base URL is required.")
        sys.exit(1)

    username = SERVER_ADMIN_USERNAME
    password = getpass.getpass(f"Password for {username} on {server_name}: ")
    if not password:
        logging.error("No password provided; aborting.")
        sys.exit(1)

    step(f"Authentication -> {server_name}")
    token = generate_server_token(admin_base, username, password, exp_min=args.expiration_min)
    if not token:
        sys.exit(1)

    if not admin_check(admin_base, token):
        sys.exit(1)

    rows = list_registered_dbs(admin_base, token, server_name)
    write_inventory(rows, server_name)

    step("Complete")
    logging.info("Log file at %s", LOG_PATH)


if __name__ == "__main__":
    main()
