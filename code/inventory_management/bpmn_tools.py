import argparse
import os
import re
from pathlib import Path

SRC = Path(__file__).parent / "bpmn" / "inventory_management.bpmn"

_JOB = re.compile(r'(<zeebe:taskDefinition\s+type=")([^"]+)(")')
_MSG = re.compile(r'(<bpmn:message\s+id="[^"]+"\s+name=")([^"]+)(")')


def apply_prefix(xml, prefix):
    if not prefix:
        return xml

    def sub(m):
        name = m.group(2)
        return m.group(0) if name.startswith(prefix) else f"{m.group(1)}{prefix}{name}{m.group(3)}"

    return _MSG.sub(sub, _JOB.sub(sub, xml))


def main():
    from dotenv import load_dotenv
    load_dotenv()
    ap = argparse.ArgumentParser()
    ap.add_argument("--prefix", default=os.getenv("CAMUNDA_PREFIX", ""))
    ap.add_argument("-o", "--out", default="build/inventory_management.bpmn")
    args = ap.parse_args()
    out = Path(args.out)
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(apply_prefix(SRC.read_text(encoding="utf-8"), args.prefix), encoding="utf-8")
    print(f"Wrote {out} (prefix={args.prefix!r})")


if __name__ == "__main__":
    main()
