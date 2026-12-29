"""Writes the REAL executor's #get-schema JSON for a contract: python tools/real_engine/export_schema.py contracts/X.py docs/contract_schema.json"""
import asyncio, json, sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
import gvm_harness as h


async def main():
    dep, sch = await h.deploy_then_call(Path(sys.argv[1]).read_bytes())
    assert dep.result_kind.name == "RETURN" and sch.result_kind.name == "RETURN"
    schema = json.loads(sch.result_data) if isinstance(sch.result_data, str) else sch.result_data
    Path(sys.argv[2]).write_text(json.dumps(schema, indent=2, sort_keys=True) + "\n")
    print("schema written:", sys.argv[2], len(schema.get("methods", {})), "methods")

asyncio.run(main())
