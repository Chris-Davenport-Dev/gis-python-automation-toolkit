"""
Export a site-wide service request-count report from ArcGIS Server.

Walks every folder on an ArcGIS Server site, builds a temporary usage report
through the Admin REST API for a user-specified time window, exports the
per-service request counts to CSV, then deletes the temporary report.

PUBLIC-SAFE EXAMPLE: the server name below is a sample. Credentials are
prompted at runtime and never stored.
"""

import http.client as httplib
import urllib.parse as urlparse
import urllib.request as urllib2
import ssl
import json
import time
import uuid
import sys
import csv
import getpass

# Accept self-signed certificates on internal servers (tighten where possible).
ssl._create_default_https_context = ssl._create_unverified_context

SERVER_NAME = "sample-server.example.com"  # replace with your ArcGIS Server host
SERVER_PORT = "6443"


def main(argv=None):
    print("\nExports the total number of requests for all services on an ArcGIS Server site.\n")

    username = input("Enter admin username: ")
    password = getpass.getpass("Enter admin password: ")

    # Report window, converted to Unix milliseconds as the Admin API expects.
    from_time_input = input("Enter report start time (YYYY-MM-DD HH:MM): ")
    to_time_input = input("Enter report end time (YYYY-MM-DD HH:MM): ")
    from_time = int(time.mktime(time.strptime(from_time_input, "%Y-%m-%d %H:%M")) * 1000)
    to_time = int(time.mktime(time.strptime(to_time_input, "%Y-%m-%d %H:%M")) * 1000)

    file_name = input("Output CSV file name (e.g., sample_output.csv): ")

    token = get_token(username, password, SERVER_NAME, SERVER_PORT)
    if not token:
        print("Could not generate a token. Please check your credentials.")
        return

    try:
        services = get_service_list(SERVER_NAME, SERVER_PORT, token)
    except Exception as e:
        print(f"Failed to retrieve service list: {e}")
        return

    print(f"Total services found: {len(services)}")

    # Create a temporary usage report covering every service.
    report_name = uuid.uuid4().hex
    create_url = f"https://{SERVER_NAME}:{SERVER_PORT}/arcgis/admin/usagereports/add"
    stats_definition = {
        "reportname": report_name,
        "since": "CUSTOM",
        "queries": [{
            "resourceURIs": services,
            "metrics": ["RequestCount"],
        }],
        "from": from_time,
        "to": to_time,
        "metadata": {
            "temp": True,
            "tempTimer": int(time.time() * 1000),
        },
    }
    post_and_load_json(create_url, token, {"usagereport": json.dumps(stats_definition)})

    # Query the report data across all machines in the site.
    query_url = f"https://{SERVER_NAME}:{SERVER_PORT}/arcgis/admin/usagereports/{report_name}/data"
    report_data = post_and_load_json(query_url, token, {"filter": {"machines": "*"}})

    with open(file_name, "w", newline="") as output:
        writer = csv.writer(output)
        writer.writerow(["Service Name", "RequestCount"])
        for dataset in report_data["report"]["report-data"]:
            for service_metric in dataset:
                name = service_metric["resourceURI"]
                total = sum(int(count) for count in service_metric["data"] if count)
                writer.writerow([name, total])

    # Clean up: usage reports are server-side objects, so delete the temp report.
    delete_url = f"https://{SERVER_NAME}:{SERVER_PORT}/arcgis/admin/usagereports/{report_name}/delete"
    post_and_load_json(delete_url, token)

    print(f"\nReport complete. Output saved to: {file_name}")


def post_and_load_json(url, token=None, postdata=None):
    """POST to an Admin REST endpoint and return parsed JSON, raising on errors."""
    if not postdata:
        postdata = {}
    if token and "token" not in postdata:
        postdata["token"] = token
    postdata["f"] = "json"

    encoded = urlparse.urlencode(postdata).encode("utf-8")
    req = urllib2.Request(url, data=encoded)

    with urllib2.urlopen(req) as response:
        if response.getcode() != 200:
            raise Exception(f"Request to {url} failed with status {response.getcode()}")
        data = response.read().decode("utf-8")

    if not assert_json_success(data):
        raise Exception("Server returned error:\n" + data)

    return json.loads(data)


def get_service_list(server_name, server_port, token):
    """Gather every service on the site, including services inside folders."""
    base_url = f"https://{server_name}:{server_port}/arcgis/admin/services"
    services = []

    root = post_and_load_json(base_url, token)
    for service in root["services"]:
        services.append(f"services/{service['serviceName']}.{service['type']}")

    for folder in root["folders"]:
        folder_data = post_and_load_json(f"{base_url}/{folder}", token)
        for service in folder_data["services"]:
            services.append(f"services/{folder}/{service['serviceName']}.{service['type']}")

    return services


def get_token(username, password, server_name, server_port):
    """Generate a short-lived admin token over HTTPS."""
    token_url = "/arcgis/admin/generateToken"
    params = urlparse.urlencode({
        "username": username,
        "password": password,
        "client": "requestip",
        "f": "json",
    })
    headers = {
        "Content-type": "application/x-www-form-urlencoded",
        "Accept": "text/plain",
    }

    conn = httplib.HTTPSConnection(server_name, server_port)
    conn.request("POST", token_url, params, headers)
    response = conn.getresponse()

    if response.status != 200:
        conn.close()
        return ""
    data = response.read().decode()
    conn.close()

    if not assert_json_success(data):
        return ""
    return json.loads(data)["token"]


def assert_json_success(data):
    """Return False (and print messages) when an Admin REST response reports an error."""
    obj = json.loads(data)
    if "status" in obj and obj["status"] == "error":
        print(f"Error: {obj['messages']}")
        return False
    return True


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
