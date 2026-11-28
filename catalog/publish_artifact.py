import argparse
import json

from catalog.artifacts import ARTIFACT_ROOT, register_package_artifact
from catalog.db import DB


def main() -> None:
    parser = argparse.ArgumentParser(description="Register a local package artifact in Universal Software Store.")
    parser.add_argument("--package-id", required=True)
    parser.add_argument("--source", required=True, help="Path to the package file")
    parser.add_argument("--db", default=str(DB), help="SQLite catalog database path")
    parser.add_argument("--artifact-root", default=str(ARTIFACT_ROOT), help="Content-addressed artifact directory")
    args = parser.parse_args()
    result = register_package_artifact(args.package_id, args.source, args.db, args.artifact_root)
    print(json.dumps(result, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
