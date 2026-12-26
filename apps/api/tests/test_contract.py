import json

from app.cli.export_openapi import contract_path, render_contract


def test_the_committed_contract_matches_the_code() -> None:
    path = contract_path()
    assert path.exists(), f"No contract at {path}. Run: python -m app.cli.export_openapi"
    committed = json.loads(path.read_text(encoding="utf-8"))
    assert committed == json.loads(render_contract()), (
        "contracts/openapi.json is out of date. "
        "Run: docker compose exec api python -m app.cli.export_openapi, then commit it."
    )
