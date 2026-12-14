import json

file_path = "bounty-targets-data/data/hackerone_data.json"

with open(file_path, "r") as file:
    programs = json.load(file)

for program in programs[:5]:

    print("=" * 50)

    print("Program:", program.get("name"))
    print("Handle:", program.get("handle"))

    targets = program.get("targets", {})

    in_scope = targets.get("in_scope", [])
    out_scope = targets.get("out_of_scope", [])

    print("\nIn Scope:")

    for asset in in_scope:
        print(
            asset.get("asset_identifier"),
            "|",
            asset.get("asset_type")
        )

    print("\nOut of Scope:")

    for asset in out_scope:
        print(asset.get("asset_identifier"))
