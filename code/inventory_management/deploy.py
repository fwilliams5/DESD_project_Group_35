import argparse
import asyncio
import os
import shutil
from pathlib import Path

from dotenv import load_dotenv

load_dotenv()

from bpmn_tools import SRC, apply_prefix  # noqa: E402

ROOT = Path(__file__).parent


async def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--prefix", default=os.getenv("CAMUNDA_PREFIX", ""))
    ap.add_argument("--no-forms", action="store_true")
    ap.add_argument("--dry-run", action="store_true")
    args = ap.parse_args()

    build = ROOT / "build"
    shutil.rmtree(build, ignore_errors=True)
    build.mkdir()
    bpmn = build / SRC.name
    bpmn.write_text(apply_prefix(SRC.read_text(encoding="utf-8"), args.prefix), encoding="utf-8")
    files = [bpmn]
    if not args.no_forms:
        files += sorted((ROOT / "forms").glob("*.form"))
    print(f"Prefix: {args.prefix!r}")
    print("Resources:", ", ".join(f.name for f in files))
    if args.dry_run:
        return

    from camunda_orchestration_sdk import CamundaAsyncClient
    async with CamundaAsyncClient() as client:
        result = await client.deploy_resources_from_files(files)
    for p in getattr(result, "processes", []) or []:
        print(f"  process  {p.process_definition_id}  v{p.process_definition_version}")
    for f in getattr(result, "forms", []) or []:
        print(f"  form     {f.form_id}  v{f.version}")
    print("Deployed. Start workers with:  python main.py")


if __name__ == "__main__":
    asyncio.run(main())
