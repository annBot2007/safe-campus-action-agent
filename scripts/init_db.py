"""Initialize safe_agent.db in the project root without removing existing data."""

from pathlib import Path
import sys

PROJECT_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(PROJECT_ROOT / "src"))

from safe_campus_agent.database import initialize_database  # noqa: E402


if __name__ == "__main__":
    database_path = initialize_database(PROJECT_ROOT / "safe_agent.db")
    print(f"Database ready: {database_path}")
