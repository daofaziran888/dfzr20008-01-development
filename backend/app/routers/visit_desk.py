"""上门协调台接口：当天预约的入户交接视图、清洁任务接手/改派/改约/收尾、补洁排班。

路由层只做参数传递，状态流转全部在 app/services/visit_desk.py。
注意：本路由必须注册在通用资源路由 /api/{module} 之前，
否则 /api/visit-desk 会被当成模块 key 抢走。
"""
from __future__ import annotations

from typing import Any

from fastapi import APIRouter, Query

from app.services.visit_desk import visit_desk_service

router = APIRouter(prefix="/api/visit-desk", tags=["上门协调台"])


@router.get("")
def api_daily_desk(
    date: str = Query(description="协调台日期，如 2026-11-30"),
    slot: str | None = Query(default=None, description="按时段回查（含改约前原时段）"),
) -> dict[str, Any]:
    """当天协调台：按住址列出即将入户和已经完成交接的住户。"""
    return visit_desk_service.daily_desk(date, slot)


@router.get("/supplements")
def api_supplement_board(date: str = Query(description="补洁看板日期")) -> dict[str, Any]:
    """补洁看板：当天的补洁授权、排班和空档占用。"""
    return visit_desk_service.supplement_board(date)


@router.get("/receipts/{receipt_no}")
def api_get_receipt(receipt_no: str) -> dict[str, Any]:
    """按编号查入户回执。"""
    receipt = visit_desk_service.get_receipt(receipt_no)
    if receipt is None:
        return {"ok": False, "message": f"入户回执 {receipt_no} 不存在"}
    return {"ok": True, "receipt": receipt}


@router.post("/claim")
def api_claim(
    clean_id: int = Query(description="清洁任务ID"),
    worker: str = Query(description="领取人（须为当前负责人）"),
    claim_time: str = Query(default="", description="领取时间"),
) -> dict[str, Any]:
    """清洁员领取自己负责的上门任务，拿到入户回执。"""
    return visit_desk_service.claim_task(clean_id, worker, claim_time)


@router.post("/confirm-entry")
def api_confirm_entry(
    clean_id: int = Query(description="清洁任务ID"),
    worker: str = Query(description="确认入户人"),
    entry_time: str = Query(default="", description="入户时间"),
) -> dict[str, Any]:
    """确认入户：接手人变实际入户人，回执生效。"""
    return visit_desk_service.confirm_entry(clean_id, worker, entry_time)


@router.post("/reassign")
def api_reassign(
    clean_id: int = Query(description="清洁任务ID"),
    new_worker: str = Query(description="新负责人"),
    operator: str = Query(default="社区管家", description="操作人"),
) -> dict[str, Any]:
    """管家改派：未确认的接手作废，旧负责人失去入户资格。"""
    return visit_desk_service.reassign_task(clean_id, new_worker, operator)


@router.post("/reschedule")
def api_reschedule(
    clean_id: int = Query(description="清洁任务ID"),
    new_slot: str = Query(description="新上门时段"),
    receipt_no: str = Query(description="关联的入户回执编号"),
    operator: str = Query(default="社区管家", description="操作人"),
) -> dict[str, Any]:
    """改约上门时段：关联入户回执，结果写回照护计划，原时段留痕。"""
    return visit_desk_service.reschedule_task(clean_id, new_slot, receipt_no, operator)


@router.post("/close")
def api_close(
    clean_id: int = Query(description="清洁任务ID"),
    worker: str = Query(description="收尾人（须为实际入户人）"),
    checklist: str = Query(default="", description="收尾清单（上午已完成项目）"),
    close_time: str = Query(default="", description="回传时间"),
) -> dict[str, Any]:
    """收尾关单：实际到场者结束后关单，回传收尾清单并结算补洁排班。"""
    return visit_desk_service.close_task(clean_id, worker, checklist, close_time)


@router.post("/supplement-auth")
def api_supplement_auth(
    elder_id: int = Query(description="住户老人ID"),
    date: str = Query(description="授权日期"),
    mode: str = Query(description="授权模式：先预约核减 / 等清单签回"),
    items: str = Query(description="补洁项目"),
    worker: str = Query(description="指定人员"),
    morning_clean_id: int | None = Query(default=None, description="关联上午清洁单ID"),
    registrar: str = Query(default="社区管家", description="登记人"),
) -> dict[str, Any]:
    """登记下午补洁授权。"""
    return visit_desk_service.create_supplement_auth(
        elder_id, date, mode, items, worker, morning_clean_id, registrar)


@router.post("/book-supplement")
def api_book_supplement(
    auth_id: int = Query(description="补洁授权ID"),
    slot: str = Query(description="申请的空档时段"),
) -> dict[str, Any]:
    """用下午授权登记补洁排班，空档先兑付先得。"""
    return visit_desk_service.book_supplement(auth_id, slot)
