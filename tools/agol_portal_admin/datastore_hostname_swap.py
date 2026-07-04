"""
Swap SQL Server instance hostnames inside ArcGIS Server service configurations.

During a database server migration, every published service that references an
enterprise geodatabase still points at the OLD SQL instance inside its service
manifests (arcgisinput) and config-store entries. This script discovers every
affected service and rewrites the hostname in:

  - manifest.json / manifest.xml
  - serviceconfiguration.json
  - *.ImageServer.json and *.mapx documents
  - packed .msd archives (extracted, updated, and re-zipped)

DESIGN: dry-run first. Run with DRY_RUN = True to get a full preview log of
every file that WOULD change, review it, then flip DRY_RUN to False.

OPERATION NOTES:
  1) Stop the "ArcGIS Server" Windows service BEFORE running.
  2) Run with DRY_RUN = True and review the log.
  3) Set DRY_RUN = False and run again to apply.
  4) Start ArcGIS Server and validate services.

PUBLIC-SAFE EXAMPLE: all paths and instance names below are samples.
"""

import os
import re
import json
import shutil
import zipfile
import datetime
import logging
import sys
import xml.etree.ElementTree as ET
from zipfile import ZipFile

try:
    import arcpy
except Exception:
    arcpy = None  # arcpy is optional; only used for its scratch folder

# -----------------------------
# CONFIG (edit these as needed)
# -----------------------------
arcgisInputDirectory = r"C:\GIS_Automation\sample_project\arcgisserver\directories\arcgissystem\arcgisinput"
configStoreDirectory = r"C:\GIS_Automation\sample_project\arcgisserver\config-store\services"

scratch_fallback = os.environ.get("TEMP", r"C:\GIS_Automation\sample_project\temp")
if arcpy and getattr(arcpy.env, "scratchFolder", None):
    tempDirectory = arcpy.env.scratchFolder or scratch_fallback
else:
    tempDirectory = scratch_fallback
os.makedirs(tempDirectory, exist_ok=True)

# INSTANCE RENAME: old and new SQL Server host (use 'server\\instance' for named instances)
originalSQLInstance = "SAMPLE-SQL-OLD"
newSQLInstance = "SAMPLE-SQL-NEW"

# DRY RUN TOGGLE — preview only until you set this to False
DRY_RUN = True

# Logging
log_dir = r"C:\GIS_Automation\sample_project\logs\hostnameSwap"
os.makedirs(log_dir, exist_ok=True)
log_path = os.path.join(log_dir, f"egdb_swap_{datetime.datetime.now().strftime('%Y%m%d_%H%M%S')}.log")
logging.basicConfig(filename=log_path, level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s")
logging.getLogger().addHandler(logging.StreamHandler(sys.stdout))

# ---------------------------------
# Helpers
# ---------------------------------

def replace_text(obj, find, repl):
    """Recursively replace text within a JSON-like structure."""
    if isinstance(obj, dict):
        return {k: replace_text(v, find, repl) for k, v in obj.items()}
    elif isinstance(obj, list):
        return [replace_text(v, find, repl) for v in obj]
    elif isinstance(obj, str):
        return obj.replace(find, repl)
    return obj


def extract_portion_ignore_case(text, pattern):
    """Return the matched portion using a case-insensitive regex; None if no match."""
    if not isinstance(text, str):
        return None
    m = re.search(pattern, text, flags=re.IGNORECASE)
    return m.group() if m else None


def write_json(path, data):
    if DRY_RUN:
        logging.info(f"[DRY-RUN] Would write JSON: {path}")
        return
    with open(path, "w", encoding="utf-8") as f:
        json.dump(data, f, indent=4)
    logging.info(f"[UPDATED] {path}")


def write_text(path, text):
    if DRY_RUN:
        logging.info(f"[DRY-RUN] Would write text: {path}")
        return
    with open(path, "w", encoding="utf-8") as f:
        f.write(text)
    logging.info(f"[UPDATED] {path}")


def _prep_instances():
    """Escape backslashes so named instances survive regex substitution."""
    if "\\" in originalSQLInstance:
        return originalSQLInstance.replace("\\", "\\\\"), newSQLInstance.replace("\\", "\\\\")
    return originalSQLInstance, newSQLInstance


def _swap(text):
    """Case-insensitively swap the instance name (and bare server name) in a string."""
    sqlInstance, updateSQLInstance = _prep_instances()
    updated = re.sub(sqlInstance, updateSQLInstance, text, flags=re.IGNORECASE)
    if "\\" in sqlInstance:
        updated = re.sub(sqlInstance.split("\\\\")[0], updateSQLInstance.split("\\\\")[0],
                         updated, flags=re.IGNORECASE)
    return updated

# ---------------------------------
# XML updaters
# ---------------------------------

def updateManifestMXD(xml_file_path):
    """Update WorkspaceConnectionString references in extracted MSD content
    (services originally published from ArcMap)."""
    logging.info(f"Updating MXD XML: {xml_file_path}")
    tree = ET.parse(xml_file_path)
    root = tree.getroot()

    for database in root.findall(".//DataConnection"):
        wcs = database.find("WorkspaceConnectionString")
        if wcs is not None and wcs.text:
            wcs.text = _swap(wcs.text)

    root.set("xmlns:xs", "http://www.w3.org/2001/XMLSchema")
    root.set("xmlns:typens", "http://www.esri.com/schemas/ArcGIS/10.1")
    write_text(xml_file_path, ET.tostring(root, encoding="utf-8").decode("utf-8"))


def updateManifestXML(xml_file_path):
    """Update SVCDatabase entries in manifest.xml (name, server, and both
    connection strings — each updated from its OWN text)."""
    logging.info(f"Updating manifest XML: {xml_file_path}")
    tree = ET.parse(xml_file_path)
    root = tree.getroot()

    for database in root.findall(".//SVCDatabase"):
        for tag in ("Name", "OnServerName", "OnPremiseConnectionString", "OnServerConnectionString"):
            el = database.find(tag)
            if el is not None and el.text:
                el.text = _swap(el.text)

    write_text(xml_file_path, ET.tostring(root, encoding="utf-8").decode("utf-8"))

# ---------------------------------
# JSON updaters
# ---------------------------------

def updateJSONFile(filePath, filedata, dbInfo):
    """Replace the matched instance portion (resolving case) with the new instance."""
    sqlInstance, _ = _prep_instances()
    extracted = extract_portion_ignore_case(dbInfo, sqlInstance)
    if not extracted:
        logging.info(f"[SKIP] No match in {filePath}")
        return
    modified = replace_text(filedata, extracted, newSQLInstance)
    if "\\" in originalSQLInstance:
        modified = replace_text(modified, extracted.split("\\")[0], newSQLInstance.split("\\")[0])

    # ImageServer configs referencing an EGDB must not be flagged as hosted.
    try:
        if modified.get("type") == "ImageServer":
            modified.setdefault("portalProperties", {})
            modified["portalProperties"]["isHosted"] = False
    except Exception:
        pass

    write_json(filePath, modified)


def readJSON(filePath):
    """Scan the known places where workspace connection strings live and update them."""
    logging.info(f"Scanning JSON: {filePath}")
    try:
        with open(filePath, "r", encoding="utf-8") as f:
            data = json.load(f)
    except Exception as ex:
        logging.error(f"[ERROR] Unable to read JSON {filePath}: {ex}")
        return

    changed = False

    def _maybe(dbInfo):
        nonlocal changed
        updateJSONFile(filePath, data, dbInfo)
        changed = True

    def _check(value):
        if isinstance(value, str) and originalSQLInstance.lower() in value.lower():
            _maybe(value)

    try:
        _check(data.get("featureTable", {}).get("dataConnection", {}).get("workspaceConnectionString"))
    except AttributeError:
        pass
    try:
        _check(data.get("dataConnection", {}).get("workspaceConnectionString"))
    except AttributeError:
        pass

    for db in data.get("databases", []) if isinstance(data.get("databases"), list) else []:
        _check(db.get("onServerConnectionString", ""))
        _check(db.get("onPremiseConnectionString", ""))

    for lyr in data.get("layerDefinitions", []) if isinstance(data.get("layerDefinitions"), list) else []:
        try:
            if lyr.get("type") == "CIMFeatureLayer":
                _check(lyr["featureTable"]["dataConnection"]["workspaceConnectionString"])
        except (KeyError, TypeError):
            continue

    for tbl in data.get("tableDefinitions", []) if isinstance(data.get("tableDefinitions"), list) else []:
        try:
            if tbl.get("type") == "CIMStandaloneTable":
                _check(tbl["dataConnection"]["workspaceConnectionString"])
        except (KeyError, TypeError):
            continue

    svc = data.get("service")
    if isinstance(svc, dict) and svc.get("type") == "ImageServer":
        props = svc.get("properties", {})
        _check(props.get("path") or props.get("connectionString"))

    props = data.get("properties")
    if isinstance(props, dict):
        _check(props.get("path") or props.get("connectionString"))

    if not changed:
        logging.info(f"[NO-CHANGE] {filePath}")

# ---------------------------------
# MSD re-pack
# ---------------------------------

def zipMSD(extractLocation, tempDirectory, msdFileName):
    """Re-zip an extracted MSD folder into a new MSD archive."""
    newMSDFile = os.path.join(tempDirectory, msdFileName)
    with zipfile.ZipFile(newMSDFile, "w", zipfile.ZIP_DEFLATED) as msdzip:
        base_len = len(extractLocation)
        for root, dirs, files in os.walk(extractLocation):
            folder = root[base_len:]
            for file in files:
                msdzip.write(os.path.join(root, file), os.path.join(folder, file))
    return newMSDFile

# ---------------------------------
# MAIN
# ---------------------------------

if __name__ == "__main__":
    logging.info("========== DRY RUN: %s ==========", DRY_RUN)
    logging.info("ArcGIS Input : %s", arcgisInputDirectory)
    logging.info("Config Store : %s", configStoreDirectory)
    logging.info("Old Instance : %s", originalSQLInstance)
    logging.info("New Instance : %s", newSQLInstance)

    # Discover services whose manifests reference an enterprise geodatabase.
    serviceDirectories = []
    for root, dirs, files in os.walk(arcgisInputDirectory):
        dirs[:] = [d for d in dirs if d != "Hosted"]  # hosted services keep their own stores

        for name in files:
            if name != "manifest.json":
                continue
            json_file_path = os.path.join(root, name)
            try:
                with open(json_file_path, "r", encoding="utf-8") as f:
                    filedata = json.load(f)
            except Exception as ex:
                logging.error(f"[ERROR] Reading manifest.json {json_file_path}: {ex}")
                continue

            for database in filedata.get("databases", []):
                try:
                    if "esriDataSourcesGDB.SdeWorkspaceFactory" in database.get("onServerWorkspaceFactoryProgID", ""):
                        rel_piece = json_file_path.split(arcgisInputDirectory)[1].split("\\")[1]
                        for base in (arcgisInputDirectory, configStoreDirectory):
                            target = os.path.join(base, rel_piece)
                            if target not in serviceDirectories:
                                serviceDirectories.append(target)
                        logging.info(f"[TARGET] {rel_piece}")
                except Exception:
                    continue

    # Apply updates to every discovered service directory.
    for directory in serviceDirectories:
        logging.info("\n########## Processing directory: %s ##########", directory)

        for root, dirs, files in os.walk(directory):
            dirs[:] = [d for d in dirs if d != "Hosted"]

            for name in files:
                p = os.path.join(root, name)

                if name == "manifest.xml":
                    updateManifestXML(p)
                elif name in ("manifest.json", "serviceconfiguration.json"):
                    readJSON(p)
                elif ".ImageServer.json" in name and ".rlock" not in name:
                    readJSON(p)
                elif name.endswith(".mapx"):
                    readJSON(p)
                elif name.endswith(".msd"):
                    # MSDs are zip archives: extract, update contents, re-pack, replace.
                    service = root.split(".")[0].split("\\")[-1]
                    extractLocation = os.path.join(tempDirectory, f"msd_extract_{service}")
                    os.makedirs(extractLocation, exist_ok=True)

                    try:
                        with ZipFile(p, "r") as zipObj:
                            logging.info(f"Extracting MSD for service: {service}")
                            zipObj.extractall(extractLocation)
                    except Exception as ex:
                        logging.error(f"[ERROR] Extracting MSD {p}: {ex}")
                        continue

                    for dpath, dnames, fnames in os.walk(extractLocation):
                        for fn in fnames:
                            fpath = os.path.join(dpath, fn)
                            try:
                                if fn.endswith(".json"):
                                    readJSON(fpath)
                                elif fn.endswith(".xml") and r"\extracted\v101" in p:
                                    updateManifestMXD(fpath)
                            except Exception as ex:
                                logging.error(f"[ERROR] Updating extracted file {fpath}: {ex}")

                    logging.info("Rebuilding updated MSD")
                    new_msd = zipMSD(extractLocation, tempDirectory, name)

                    if DRY_RUN:
                        logging.info(f"[DRY-RUN] Would replace MSD: {p} with {new_msd}")
                    else:
                        try:
                            shutil.move(new_msd, p)
                            logging.info(f"[UPDATED] Replaced MSD: {p}")
                        except Exception as ex:
                            logging.error(f"[ERROR] Replacing MSD {p}: {ex}")

    # Clean up temp extraction content (contents only, not the temp dir itself).
    logging.info("\nCleaning up temp directory contents")
    for root, dirs, files in os.walk(tempDirectory):
        for f in files:
            try:
                os.remove(os.path.join(root, f))
            except Exception:
                pass
        for d in dirs:
            shutil.rmtree(os.path.join(root, d), ignore_errors=True)

    logging.info("\n========== COMPLETE — see log for details ==========")
    logging.info("Log path: %s", log_path)
