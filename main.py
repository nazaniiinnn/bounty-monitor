
import subprocess
import sys
from pathlib import Path

import save_scope
import compare_scope
import notify


BASE_DIR = Path(__file__).resolve().parent
REPO_DIR = BASE_DIR / "bounty-targets-data"


def update_repository():
    print("\n[1/4] Updating bounty-targets-data...")

    if not REPO_DIR.exists():
        print("[-] Repository directory not found!")
        return False

    try:
        subprocess.run(
            ["git", "pull", "--ff-only"],
            cwd=REPO_DIR,
            check=True
        )

        print("[+] Repository updated successfully!")
        return True

    except subprocess.CalledProcessError:
        print("[-] Git update failed!")
        return False

    except OSError as error:
        print("[-] Git execution error:", type(error).__name__)
        return False


def run_pipeline():
    print("=" * 50)
    print("       NORYNIX BOUNTY MONITOR")
    print("=" * 50)

    # Step 1: Update repository
    if not update_repository():
        return False

    # Step 2: Extract and save scopes
    print("\n[2/4] Extracting program scopes...")

    try:
        save_scope.main()
        print("[+] Scope extraction completed!")

    except Exception as error:
        print("[-] Scope extraction failed:", type(error).__name__)
        return False

    # Step 3: Compare snapshots
    print("\n[3/4] Comparing snapshots...")

    try:
        comparison_success = compare_scope.main()

        if not comparison_success:
            print("[-] Scope comparison failed!")
            return False

    except Exception as error:
        print("[-] Comparison error:", type(error).__name__)
        return False

    # Step 4: Send Telegram notification
    print("\n[4/4] Sending Telegram notification...")

    try:
        notification_success = notify.main()

        if not notification_success:
            print("[-] Notification failed!")
            return False

    except Exception as error:
        print("[-] Notification error:", type(error).__name__)
        return False

    print("\n" + "=" * 50)
    print("[+] BOUNTY MONITOR COMPLETED SUCCESSFULLY!")
    print("=" * 50)

    return True


if __name__ == "__main__":
    success = run_pipeline()
    sys.exit(0 if success else 1)
