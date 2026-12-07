#!/usr/bin/env python
"""写入虚构测试数据（幂等）。

用法：python scripts/seed_db.py
需要环境变量 DATABASE_URL。
"""
from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from sqlalchemy import select  # noqa: E402

from app.config import load_database_url  # noqa: E402
from app import db  # noqa: E402
from app.models import IpOutput, IpOutputReviewItem, IpOutputVersion  # noqa: E402
from app.seed_data import SEED_QUOTES, actor_id, org_id, site_id  # noqa: E402


def main() -> int:
    from app.config import load_database_url

    db.init_engine(load_database_url())
    session = db.SessionLocal()
    created = 0
    try:
        for seed in SEED_QUOTES:
            output = session.execute(
                select(IpOutput).where(IpOutput.program_ref == seed.program_ref)
            ).scalars().first()
            if output is None:
                output = IpOutput(
                    org_id=org_id(),
                    site_id=site_id(),
                    created_by=actor_id(),
                    title=f"{seed.program_ref} 节目条目",
                    program_ref=seed.program_ref,
                )
                session.add(output)
                session.flush()
            version = session.execute(
                select(IpOutputVersion).where(
                    IpOutputVersion.output_id == output.id,
                    IpOutputVersion.quote_text == seed.text,
                )
            ).scalars().first()
            if version is None:
                version = IpOutputVersion(
                    org_id=org_id(),
                    site_id=site_id(),
                    created_by=actor_id(),
                    output_id=output.id,
                    version_no=1,
                    quote_text=seed.text,
                    content=None,
                )
                session.add(version)
                session.flush()
            review = session.execute(
                select(IpOutputReviewItem).where(
                    IpOutputReviewItem.version_id == version.id,
                    IpOutputReviewItem.status == seed.review_status,
                )
            ).scalars().first()
            if review is None:
                session.add(IpOutputReviewItem(
                    org_id=org_id(),
                    site_id=site_id(),
                    created_by=actor_id(),
                    output_id=output.id,
                    version_id=version.id,
                    status=seed.review_status,
                    reviewer_id=actor_id() if seed.review_status == "approved" else None,
                ))
            created += 1
        session.commit()
    finally:
        session.close()
    print(f"seeded {created} 条虚构金句")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
