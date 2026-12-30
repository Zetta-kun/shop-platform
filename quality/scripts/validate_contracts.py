"""Validate data contracts (syntax) and events (schema compliance).

Usage:
    uv run python quality/scripts/validate_contracts.py
    uv run python quality/scripts/validate_contracts.py --event orders '{"order_id":"..."}'
"""

from __future__ import annotations

import argparse
import json
import re
import sys
import uuid
from datetime import datetime
from pathlib import Path

import yaml

CONTRACTS_DIR = Path(__file__).parent.parent / "contracts"


def load_contract(name: str) -> dict:
    path = CONTRACTS_DIR / f"{name}.yaml"
    if not path.exists():
        raise FileNotFoundError(f"Contract not found: {path}")
    return yaml.safe_load(path.read_text(encoding="utf-8"))


def validate_contracts_syntax() -> int:
    files = sorted(CONTRACTS_DIR.glob("*.yaml"))
    if not files:
        print("No contracts found")
        return 1

    errors = 0
    for f in files:
        try:
            data = yaml.safe_load(f.read_text(encoding="utf-8"))
            name = data["metadata"]["name"]
            version = data["metadata"]["version"]
            required = data["schema"]["required"]
            props = data["schema"]["properties"]
            missing = set(required) - set(props.keys())
            if missing:
                print(f"FAIL {f.name}: required fields missing from properties: {missing}")
                errors += 1
            else:
                print(f"OK   {f.name}: name={name}, version={version}, required={len(required)}")
        except yaml.YAMLError as e:
            print(f"FAIL {f.name}: YAML parse error: {e}")
            errors += 1
        except KeyError as e:
            print(f"FAIL {f.name}: missing field: {e}")
            errors += 1

    print(f"\n{'OK' if errors == 0 else 'FAIL'} Validated {len(files)} contract(s), {errors} error(s)")
    return 0 if errors == 0 else 1


def validate_event(contract_name: str, event_json: str) -> int:
    contract = load_contract(contract_name)
    event = json.loads(event_json)

    errors: list[str] = []
    required = contract["schema"]["required"]
    for field in required:
        if field not in event:
            errors.append(f"missing required field: {field}")

    props = contract["schema"]["properties"]
    type_map = {
        "string": str,
        "number": (int, float),
        "integer": int,
        "boolean": bool,
    }
    for field, spec in props.items():
        if field not in event:
            continue
        value = event[field]
        expected_type = type_map.get(spec.get("type", "string"))
        if expected_type and not isinstance(value, expected_type):
            errors.append(f"{field}: expected {spec['type']}, got {type(value).__name__}")
            continue

        if "enum" in spec and value not in spec["enum"]:
            errors.append(f"{field}: {value!r} not in {spec['enum']}")

        if (
            "pattern" in spec
            and isinstance(value, str)
            and not re.match(spec["pattern"], value)
        ):
            errors.append(f"{field}: {value!r} does not match pattern {spec['pattern']!r}")

        if (
            "minimum" in spec
            and isinstance(value, (int, float))
            and value < spec["minimum"]
        ):
            errors.append(f"{field}: {value} < minimum {spec['minimum']}")
        if (
            "maximum" in spec
            and isinstance(value, (int, float))
            and value > spec["maximum"]
        ):
            errors.append(f"{field}: {value} > maximum {spec['maximum']}")

        if spec.get("format") == "uuid" and isinstance(value, str):
            try:
                uuid.UUID(value)
            except ValueError:
                errors.append(f"{field}: invalid uuid: {value!r}")

        if spec.get("format") == "date-time" and isinstance(value, str):
            try:
                datetime.fromisoformat(value)
            except ValueError:
                errors.append(f"{field}: invalid date-time: {value!r}")

    if errors:
        print(f"FAIL Event violates contract '{contract_name}':")
        for e in errors:
            print(f"   - {e}")
        return 1
    print(f"OK   Event satisfies contract '{contract_name}'")
    return 0


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--event", nargs=2, metavar=("CONTRACT", "JSON"),
                        help="Validate event JSON against contract")
    args = parser.parse_args()

    if args.event:
        return validate_event(args.event[0], args.event[1])
    return validate_contracts_syntax()


if __name__ == "__main__":
    sys.exit(main())
