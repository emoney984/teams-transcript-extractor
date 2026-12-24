"""Turn a Power Automate package export into clean source files in src/.

Usage: python scripts/clean_export.py path/to/export.zip

Replaces account, tenant, calendar, drive, file and connection identifiers.
Does not change flow logic: make logic changes in the Power Automate designer.
IDs are derived from names, so cleaning a newer export gives a small diff.
"""
import json
import shutil
import sys
import uuid
import zipfile
from pathlib import Path

SRC = Path(__file__).resolve().parent.parent / "src"
NAMESPACE = uuid.uuid5(uuid.NAMESPACE_URL, "teams-transcript-extractor")
FIXED_TIME = "2000-01-01T00:00:00.0000000Z"
TEMPLATE_FILE = "REPLACE_WITH_TEMPLATE_FILE"


def new_id(name):
    return str(uuid.uuid5(NAMESPACE, name))


def clean_actions(node, name="root"):
    """Reset per-action metadata and user-specific parameters, recursively."""
    if isinstance(node, list):
        for item in node:
            clean_actions(item, name)
        return
    if not isinstance(node, dict):
        return
    meta = node.get("metadata")
    if isinstance(meta, dict) and "operationMetadataId" in meta:
        node["metadata"] = {"operationMetadataId": new_id("action/" + name)}
    params = node.get("parameters")
    if isinstance(params, dict):
        for key, value in (
            ("calendarId", "REPLACE_WITH_CALENDAR"),
            ("drive", "REPLACE_WITH_DRIVE"),
            ("file", TEMPLATE_FILE),
        ):
            if key in params:
                params[key] = value
    for key, value in node.items():
        clean_actions(value, key)


def main():
    if len(sys.argv) != 2:
        sys.exit(__doc__)
    with zipfile.ZipFile(sys.argv[1]) as archive:
        files = {n: json.loads(archive.read(n)) for n in archive.namelist() if not n.endswith("/")}

    manifest = files["manifest.json"]
    resources = manifest["resources"]
    flows = [k for k, v in resources.items() if v["type"] == "Microsoft.Flow/flows"]
    if len(flows) != 1:
        sys.exit("Expected exactly one flow in the package.")
    old_flow = flows[0]

    # Name each resource by what it is, then derive its new ID from that name.
    ids = {old_flow: new_id("flow")}
    for key, res in resources.items():
        if res["type"] == "Microsoft.PowerApps/apis":
            ids[key] = new_id("api/" + res["name"])
    for key, res in resources.items():
        if res["type"] == "Microsoft.PowerApps/apis/connections":
            api = resources[res["dependsOn"][0]]
            ids[key] = new_id("connection/" + api["name"])
            res["details"]["displayName"] = api["details"]["displayName"] + " connection"
    unknown = set(resources) - set(ids)
    if unknown:
        sys.exit("Unsupported resource types: " + ", ".join(resources[k]["type"] for k in unknown))

    details = manifest["details"]
    details.update(createdTime=FIXED_TIME, packageTelemetryId=new_id("telemetry"),
                   creator="N/A", sourceEnvironment="")

    base = f"Microsoft.Flow/flows/{old_flow}/"
    definition = files[base + "definition.json"]
    flow_id = new_id("flow-definition")
    definition["name"] = flow_id
    definition["id"] = "/providers/Microsoft.Flow/flows/" + flow_id
    props = definition["properties"]
    props["definition"]["metadata"] = {"provisioningMethod": "FromDefinition"}
    for section in ("triggers", "actions"):
        clean_actions(props["definition"][section])
    for key, ref in props["connectionReferences"].items():
        ref["connectionName"] = "placeholder-" + key

    if SRC.exists():
        shutil.rmtree(SRC)
    for name, data in files.items():
        text = json.dumps(data, indent=2, ensure_ascii=False) + "\n"
        for old, new in ids.items():
            name, text = name.replace(old, new), text.replace(old, new)
        target = (SRC / name).resolve()
        if SRC not in target.parents:
            sys.exit("Unsafe path in archive: " + name)
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text(text, encoding="utf-8", newline="\n")
    print(f"Wrote {len(files)} files to {SRC}")
    print("Next: python scripts/check_private.py, then python scripts/build.py")


if __name__ == "__main__":
    main()
