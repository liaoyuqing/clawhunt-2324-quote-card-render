#!/usr/bin/env python
"""核对业务表的统一 7 字段（id/org_id/site_id/created_at/created_by/updated_at/deleted_at）。

用法：python scripts/check_schema.py
需要 DATABASE_URL（PostgreSQL 16）。
"""
from __future__ import annotations

import os
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

COMMON = ["id", "org_id", "site_id", "created_at", "created_by", "updated_at", "deleted_at"]
BUSINESS_TABLES = ["ip_outputs", "ip_output_versions", "ip_output_review_items", "ip_quote_card_renders"]
COLUMN_SQL = "select column_name from information_schema.columns where table_schema = :schema and table_name = :t"


def main() -> int:
    from sqlalchemy import create_engine, text

    url = os.environ.get("DATABASE_URL")
    if not url:
        print("缺少环境变量 DATABASE_URL")
        return 2
    engine = create_engine(url)
    failures = []
    with engine.connect() as conn:
        version = conn.execute(text("select version()")).scalar()
        print("version: %s" % version.split(",")[0])
        for table in BUSINESS_TABLES:
            rows = conn.execute(text(COLUMN_SQL), {"t": table, "schema": "public"}).fetchall()
            cols = [row[0] for row in rows]
            missing = [c for c in COMMON if c not in cols]
            ok = not missing
            if not ok:
                failures.append(table)
            print("  %-24s cols=%-3d 7字段=%s %s" % (table, len(cols), "OK" if ok else "MISSING", missing))
    if failures:
        print("FAILED: %s" % failures)
        return 1
    print("PASS: 4 张业务表都带统一的 7 个公共字段")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
