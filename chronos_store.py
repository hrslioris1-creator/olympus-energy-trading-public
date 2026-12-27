"""Private, local CHRONOS II snapshot store. Never deployed to Pages."""

import argparse
import json
import math
import os
from datetime import datetime
from pathlib import Path


def validate(data):
    if not isinstance(data["sources"], list) or not isinstance(data["errors"], list):
        raise ValueError("Invalid metadata")
    datetime.fromisoformat(data["created"].replace("Z", "+00:00"))
    for source in data["sources"]:
        if not isinstance(source["name"], str) or not isinstance(
            source["config"], dict
        ):
            raise ValueError("Invalid source")
    for item in data["errors"] + data["points"]:
        if type(item["source"]) is not int or not 0 <= item["source"] < len(
            data["sources"]
        ):
            raise ValueError("Unknown source")
    seen = set()
    for p in data["points"]:
        key = (p["market"], p["cur"], p["step"], p["t"])
        if (
            key in seen
            or p["market"] not in ("Greece", "Italy", "Bulgaria", "Romania")
            or p["cur"] not in ("EUR", "RON", "BGN", "USD", "GBP")
            or p["step"] not in (15, 60)
            or type(p["t"]) is not int
            or abs(p["t"]) > 9e12
            or p["t"] % (60000 * p["step"])
            or type(p["value"]) not in (int, float)
            or not math.isfinite(p["value"])
            or abs(p["value"]) > 1e12
        ):
            raise ValueError("Invalid or duplicate observation")
        seen.add(key)


def init(db):
    db.execute("""CREATE TABLE IF NOT EXISTS chronos_versions(
        version bigint GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
        dataset text NOT NULL, stored_at timestamptz NOT NULL DEFAULT now(),
        snapshot jsonb NOT NULL CHECK(jsonb_typeof(snapshot->'points')='array'))""")


def save(db, name, data):
    validate(data)
    return db.execute(
        """INSERT INTO chronos_versions(dataset,snapshot)
        VALUES (%s,%s::jsonb) RETURNING version""",
        (name, json.dumps(data, allow_nan=False)),
    ).fetchone()[0]


def fetch(db, name, version):
    row = db.execute(
        "SELECT snapshot FROM chronos_versions WHERE dataset=%s AND version=%s",
        (name, version),
    ).fetchone()
    if not row:
        raise ValueError("Unknown dataset/version")
    return row[0]


def main():
    import psycopg

    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("dataset")
    cmds = parser.add_subparsers(dest="action", required=True)
    cmds.add_parser("list")
    cmds.add_parser("save").add_argument("file", type=Path)
    restore = cmds.add_parser("restore")
    restore.add_argument("version", type=int)
    restore.add_argument("file", type=Path)
    args = parser.parse_args()
    with psycopg.connect(os.environ["DATABASE_URL"]) as db:
        init(db)
        if args.action == "save":
            print(
                save(
                    db, args.dataset, json.loads(args.file.read_text(encoding="utf-8"))
                )
            )
        elif args.action == "restore":
            data = fetch(db, args.dataset, args.version)
            with args.file.open("x", encoding="utf-8") as f:
                json.dump(data, f)
        else:
            for row in db.execute(
                """SELECT version,stored_at,jsonb_array_length(snapshot->'points')
                FROM chronos_versions WHERE dataset=%s ORDER BY version DESC""",
                (args.dataset,),
            ):
                print(*row)


if __name__ == "__main__":
    main()
