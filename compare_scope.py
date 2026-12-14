
import json
import shutil
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent

DATA_DIR = BASE_DIR / "data"
HISTORY_DIR = BASE_DIR / "history"
LAST_SNAPSHOT_DIR = HISTORY_DIR / "last_snapshot"

PLATFORMS = [
    "hackerone",
    "bugcrowd",
    "intigriti",
    "yeswehack"
]


def load_json(path):
    with path.open(encoding="utf-8") as file:
        return json.load(file)


def save_json(path, data):
    with path.open("w", encoding="utf-8") as file:
        json.dump(data, file, indent=4, ensure_ascii=False)


def asset_key(asset):
    return (
        asset.get("identifier"),
        asset.get("type")
    )


def compare_assets(old_assets, new_assets):
    old_map = {asset_key(a): a for a in old_assets}
    new_map = {asset_key(a): a for a in new_assets}

    old_keys = set(old_map)
    new_keys = set(new_map)

    added = [new_map[k] for k in new_keys - old_keys]
    removed = [old_map[k] for k in old_keys - new_keys]

    modified = []

    for key in old_keys & new_keys:
        if old_map[key] != new_map[key]:
            modified.append({
                "old": old_map[key],
                "new": new_map[key]
            })

    return added, removed, modified


def compare_programs(old_program, new_program):
    changes = {}

    for scope_type in ("in_scope", "out_of_scope"):
        added, removed, modified = compare_assets(
            old_program.get(scope_type, []),
            new_program.get(scope_type, [])
        )

        if added or removed or modified:
            changes[scope_type] = {
                "added": added,
                "removed": removed,
                "modified": modified
            }

    return changes


def main():
    report = {}

    for platform in PLATFORMS:
        current_path = DATA_DIR / f"{platform}_snapshot.json"
        previous_path = LAST_SNAPSHOT_DIR / f"{platform}_snapshot.json"

        if not current_path.exists() or not previous_path.exists():
            print(f"[-] Snapshot missing: {platform}")
            return False

        old_snapshot = load_json(previous_path)
        new_snapshot = load_json(current_path)

        platform_changes = {
            "added_programs": [],
            "removed_programs": [],
            "modified_programs": []
        }

        old_ids = set(old_snapshot)
        new_ids = set(new_snapshot)

        for program_id in new_ids - old_ids:
            platform_changes["added_programs"].append({
                "id": program_id,
                "program": new_snapshot[program_id]
            })

        for program_id in old_ids - new_ids:
            platform_changes["removed_programs"].append({
                "id": program_id,
                "program": old_snapshot[program_id]
            })

        for program_id in old_ids & new_ids:
            changes = compare_programs(
                old_snapshot[program_id],
                new_snapshot[program_id]
            )

            if changes:
                platform_changes["modified_programs"].append({
                    "id": program_id,
                    "name": new_snapshot[program_id].get("name"),
                    "changes": changes
                })

        report[platform] = platform_changes

        print(f"\n[{platform.upper()}]")
        print("Added programs:", len(platform_changes["added_programs"]))
        print("Removed programs:", len(platform_changes["removed_programs"]))
        print("Modified programs:", len(platform_changes["modified_programs"]))

    report_path = HISTORY_DIR / "latest_changes.json"

    try:
        save_json(report_path, report)

        print("\n[+] Comparison completed!")
        print("[+] Report saved:", report_path)

        for platform in PLATFORMS:
            source = DATA_DIR / f"{platform}_snapshot.json"
            destination = LAST_SNAPSHOT_DIR / f"{platform}_snapshot.json"

            shutil.copy2(source, destination)

        print("[+] Last snapshots updated successfully!")

    except (OSError, ValueError) as error:
        print("[-] Comparison save error:", type(error).__name__)
        return False

    return True


if __name__ == "__main__":
    main()
