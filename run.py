"""Convenience entry point to build KB or launch FastAPI / Streamlit."""

from __future__ import annotations

import argparse
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent


def main() -> None:
    parser = argparse.ArgumentParser(description="Aegis Series-7 Knowledge System Runner")
    parser.add_argument("command", choices=["ingest", "api", "ui"], help="Action to run")
    parser.add_argument("--reingest", action="store_true", help="For ingest: rebuild from AEGIS_DATASET_DIR")
    args = parser.parse_args()

    if args.command == "ingest":
        cmd = [sys.executable, str(ROOT / "scripts" / "build_knowledge_base.py")]
        if args.reingest:
            cmd.append("--reingest")
        subprocess.run(cmd, check=True)
    elif args.command == "api":
        subprocess.run([sys.executable, "-m", "uvicorn", "api.main:app", "--host", "127.0.0.1", "--port", "8000"], cwd=str(ROOT), check=True)
    elif args.command == "ui":
        subprocess.run([sys.executable, "-m", "streamlit", "run", str(ROOT / "ui" / "app.py")], cwd=str(ROOT), check=True)


if __name__ == "__main__":
    main()
