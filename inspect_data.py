import json

file_path = "bounty-targets-data/data/hackerone_data.json"

with open(file_path, "r") as file:
    data = json.load(file)

print("Data type:", type(data).__name__)

if isinstance(data, list):
    print("First record:")
    print(json.dumps(data[0], indent=4))

elif isinstance(data, dict):
    print("Top-level keys:", list(data.keys()))
