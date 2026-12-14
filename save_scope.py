
import json
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent

SOURCE_DIR = BASE_DIR / "bounty-targets-data" / "data"
OUTPUT_DIR = BASE_DIR / "data"

PLATFORMS = {
    "hackerone": "hackerone_data.json",
    "bugcrowd": "bugcrowd_data.json",
    "intigriti": "intigriti_data.json",
    "yeswehack": "yeswehack_data.json"
}


def get_asset_identifier(asset, platform):
    if platform == "hackerone":
        return asset.get("asset_identifier")

    elif platform == "bugcrowd":
        return asset.get("target") or asset.get("uri")

    elif platform == "intigriti":
        return asset.get("endpoint")

    elif platform == "yeswehack":
        return asset.get("target")

    return None


def get_asset_type(asset, platform):
    if platform == "hackerone":
        return asset.get("asset_type")

    return asset.get("type")


def normalize_assets(assets, platform):
    normalized = []

    for asset in assets:
        identifier = get_asset_identifier(asset, platform)

        if not identifier:
            continue

        normalized.append({
            "identifier": identifier,
            "type": get_asset_type(asset, platform),
            "details": asset
        })

    return normalized


def main():
    OUTPUT_DIR.mkdir(exist_ok=True)

    for platform, filename in PLATFORMS.items():

        source_file = SOURCE_DIR / filename

        if not source_file.exists():
            raise FileNotFoundError(
                f"Source file not found: {source_file}"
            )

        with source_file.open("r", encoding="utf-8") as file:
            programs = json.load(file)

        snapshot = {}

        for index, program in enumerate(programs):

            if platform == "bugcrowd":
                program_id = (
                    f"bugcrowd_{index}_{program.get('url', '')}"
                )

            elif platform == "yeswehack":
                program_id = program.get("id")

            else:
                program_id = program.get("handle")

                if platform == "intigriti":
                    program_id = (
                        f"{program_id}_{program.get('id')}"
                    )

            if not program_id:
                continue

            targets = program.get("targets") or {}

            snapshot[str(program_id)] = {
                "name": program.get("name"),
                "url": program.get("url"),
                "in_scope": normalize_assets(
                    targets.get("in_scope", []),
                    platform
                ),
                "out_of_scope": normalize_assets(
                    targets.get("out_of_scope", []),
                    platform
                )
            }

        output_file = OUTPUT_DIR / f"{platform}_snapshot.json"

        with output_file.open("w", encoding="utf-8") as file:
            json.dump(
                snapshot,
                file,
                indent=4,
                ensure_ascii=False
            )

        print(
            f"[+] {platform}: {len(snapshot)} programs saved"
        )


if __name__ == "__main__":
    main()
