"""
╔══════════════════════════════════════════════╗
║        ATTENDANCE REPORT VIEWER              ║
╚══════════════════════════════════════════════╝
Run:  python view_attendance.py
"""

import csv
import os
import glob
from datetime import datetime

LOG_DIR = "attendance_logs"

def view():
    print("\n╔══════════════════════════════════════════════╗")
    print("║        ATTENDANCE REPORT VIEWER              ║")
    print("╚══════════════════════════════════════════════╝\n")

    files = sorted(glob.glob(os.path.join(LOG_DIR, "attendance_*.csv")), reverse=True)

    if not files:
        print("[!] No attendance logs found. Run main.py first.")
        return

    print("Available logs:")
    for i, f in enumerate(files):
        print(f"  [{i}] {os.path.basename(f)}")

    choice = input("\nEnter number to view (or ENTER for latest): ").strip()
    idx    = int(choice) if choice.isdigit() else 0
    fpath  = files[idx]

    print(f"\n{'═'*55}")
    print(f"  FILE: {os.path.basename(fpath)}")
    print(f"{'═'*55}")
    print(f"  {'NAME':<20} {'DATE':<12} {'TIME':<10} {'STATUS'}")
    print(f"  {'-'*50}")

    with open(fpath, newline="") as f:
        reader = csv.DictReader(f)
        rows   = list(reader)
        for row in rows:
            print(f"  {row['Name']:<20} {row['Date']:<12} "
                  f"{row['Time']:<10} {row['Status']}")

    print(f"{'═'*55}")
    print(f"  Total present: {len(rows)}")
    print(f"{'═'*55}\n")

if __name__ == "__main__":
    view()
