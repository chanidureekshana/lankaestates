"""Write or check the API contract (contracts/openapi.json at the repo root).

    docker compose exec api python -m app.cli.export_openapi            # write it
    docker compose exec api python -m app.cli.export_openapi --check    # fail if out of date

Run the first form after any change to an endpoint or schema, and commit the result.
The frontend and the mock server both read this file.
"""

import argparse
import json
import os
import sys
from collections.abc import Sequence
from pathlib import Path


def contract_path() -> Path:
    override = os.environ.get("CONTRACT_PATH")
    if override:
        return Path(override)
    here = Path(__file__).resolve()
    if len(here.parents) > 4:  # apps/api/app/cli/export_openapi.py -> repo root
        return here.parents[4] / "contracts" / "openapi.json"
    raise RuntimeError("Set the CONTRACT_PATH environment variable.")


def render_contract() -> str:
    from app.main import app  # imported late: it reads the environment settings

    return json.dumps(app.openapi(), indent=2, sort_keys=True, ensure_ascii=False) + "\n"


def main(argv: Sequence[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Write or check the OpenAPI contract.")
    parser.add_argument("--check", action="store_true", help="Fail if the file is out of date")
    args = parser.parse_args(argv)

    path = contract_path()
    rendered = render_contract()

    if args.check:
        if not path.exists():
            sys.stderr.write(f"Contract missing at {path}. Run without --check to create it.\n")
            return 1
        if json.loads(path.read_text(encoding="utf-8")) != json.loads(rendered):
            sys.stderr.write("The contract is out of date. Run: python -m app.cli.export_openapi\n")
            return 1
        sys.stdout.write("Contract is up to date.\n")
        return 0

    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(rendered, encoding="utf-8")
    sys.stdout.write(f"Contract written to {path}\n")
    return 0


if __name__ == "__main__":
    sys.exit(main())
