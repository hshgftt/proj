"""页面数据的清理工具。

page_data 用的是 owner_type + owner_id 的软关联（为了不被单一外键绑死），
所以删除主体时要手动清，否则会留孤儿行。
"""

from __future__ import annotations

from sqlalchemy import delete
from sqlalchemy.orm import Session

from ..models import PageData


def purge_page_data(
    db: Session, owner_type: str, owner_ids: list[int], page_code: str | None = None
) -> int:
    if not owner_ids:
        return 0
    stmt = delete(PageData).where(
        PageData.owner_type == owner_type, PageData.owner_id.in_(owner_ids)
    )
    if page_code is not None:
        stmt = stmt.where(PageData.page_code == page_code)
    result = db.execute(stmt)
    return result.rowcount or 0
