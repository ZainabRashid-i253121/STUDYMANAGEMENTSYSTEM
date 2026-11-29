"""Offline/local operator commands for backup and restoration."""
import argparse
import json
from Operational_Recovery import list_backups, restore_latest_valid_backup, verification_report, reconcile_event_statuses

parser = argparse.ArgumentParser(description="MYSMS local recovery operations")
parser.add_argument("command", choices=["list", "restore", "verify", "events"])
args = parser.parse_args()
if args.command == "list":
    print("\n".join(str(p) for p in list_backups()) or "No daily backups")
elif args.command == "restore":
    print(json.dumps(restore_latest_valid_backup(), indent=2))
elif args.command == "verify":
    print(json.dumps(verification_report(), indent=2))
else:
    print(json.dumps(reconcile_event_statuses(), indent=2))
