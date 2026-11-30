"""上门协调台领域服务：当天预约的入户交接视图与清洁任务的接手、改派、改约、收尾、补洁排班。

协调台不是第 19 个业务模块：当天预约读自 home_visit / house_clean，
协调台自己的空档、补洁授权、排班、入户回执放在 desk_* 内部表里，不计入模块清单。

业务规则：
- 清洁员只能领取自己负责的上门任务；改派后旧负责人不能继续确认入户。
- 同一户的相邻上门单各自保留交接结果，互不影响。
- 当天改约后，已入户的记录仍按原时段可回查。
- 照护计划上的改约须关联入户回执，并核对清洁任务是否已入户。
- 已在户内的清洁由实际到场者结束后才能关单。
- 下午补洁空档先兑付先得；回传旧单不能占走已经兑付的另一户时段。
"""
from __future__ import annotations

from typing import Any

from app.seed import DESK_SEED_ROWS
from app.store import store

SLOT_TABLE = "desk_slot"
AUTH_TABLE = "desk_auth"
BOOKING_TABLE = "desk_booking"
RECEIPT_TABLE = "desk_receipt"
DESK_TABLES = (SLOT_TABLE, AUTH_TABLE, BOOKING_TABLE, RECEIPT_TABLE)

ENTRY_PENDING = "未交接"
ENTRY_HANDED = "已交接"

AUTH_MODES = ("先预约核减", "等清单签回")


def _next_id(rows: list[dict[str, Any]]) -> int:
    return max((int(row.get("id", 0)) for row in rows), default=0) + 1


def _split_items(text: Any) -> list[str]:
    """把「厨房深度清洁、卫生间消毒」拆成项目列表。"""
    return [
        part.strip()
        for part in str(text or "").replace("，", "、").replace(",", "、").split("、")
        if part.strip()
    ]


def _remaining_items(auth_items: Any, done_items: Any) -> list[str]:
    """上午清单签回后仍需上门的项目 = 授权项目 − 上午已完成项目。"""
    done = set(_split_items(done_items))
    return [item for item in _split_items(auth_items) if item not in done]


class VisitDeskService:
    """上门协调台：按住址呈现当天预约，办理入户交接与补洁排班。"""

    # ------------------------------------------------------------------
    # 内部表与查询辅助
    # ------------------------------------------------------------------

    def _ensure_tables(self) -> None:
        for name in DESK_TABLES:
            store.ensure_table(name, DESK_SEED_ROWS.get(name, []))

    def _receipt_of(self, clean: dict[str, Any]) -> dict[str, Any] | None:
        number = str(clean.get("入户回执", ""))
        if not number:
            return None
        for receipt in store.rows(RECEIPT_TABLE):
            if receipt.get("回执编号") == number:
                return receipt
        return None

    def _find_slot(self, worker: str, date: str, slot: str) -> dict[str, Any] | None:
        for row in store.rows(SLOT_TABLE):
            if (row.get("人员") == worker and row.get("日期") == date
                    and row.get("时段") == slot):
                return row
        return None

    def _elder_of(self, row: dict[str, Any]) -> dict[str, Any] | None:
        elder_id = row.get("关联老人ID")
        if elder_id in (None, ""):
            return None
        return store.find("elder", int(elder_id))

    # ------------------------------------------------------------------
    # 协调台视图：按住址分组，分列即将入户与已完成交接
    # ------------------------------------------------------------------

    def _appointment(self, module: str, label: str, row: dict[str, Any]) -> dict[str, Any]:
        elder = self._elder_of(row)
        return {
            "module": module,
            "模块": label,
            "id": row.get("id"),
            "登记编号": row.get("登记编号", ""),
            "住户": elder.get("姓名", "") if elder else "",
            "关联老人ID": row.get("关联老人ID"),
            "住址": elder.get("居住地址", "未知住址") if elder else "未知住址",
            "时段": row.get("上门时段", ""),
            "原时段": row.get("原时段", ""),
            "入户时段": row.get("入户时段", ""),
            "负责人": row.get("负责人", ""),
            "接手人": row.get("接手人", ""),
            "接手状态": row.get("接手状态", ""),
            "入户状态": row.get("入户状态", ENTRY_PENDING),
            "入户回执": row.get("入户回执", ""),
            "实际入户人": row.get("实际入户人", ""),
            "入户时间": row.get("入户时间", ""),
            "清单回传": row.get("清单回传", ""),
            "status": row.get("status", ""),
        }

    @staticmethod
    def _slot_matches(appointment: dict[str, Any], slot: str) -> bool:
        """按时段回查：当前时段、改约前原时段、实际入户时段任一命中即算。"""
        target = slot.strip()
        return any(
            str(appointment.get(field, "")).strip() == target
            for field in ("时段", "原时段", "入户时段")
        )

    def daily_desk(self, date: str, slot: str | None = None) -> dict[str, Any]:
        """当天协调台：按住址列出即将入户和已经完成交接的住户。"""
        self._ensure_tables()
        appointments: list[dict[str, Any]] = []
        for row in store.rows("home_visit"):
            if str(row.get("探访日期", "")) == date:
                appointments.append(self._appointment("home_visit", "上门探访", row))
        for row in store.rows("house_clean"):
            if str(row.get("预约日期", "")) == date:
                appointments.append(self._appointment("house_clean", "居家清洁", row))
        if slot and slot.strip():
            appointments = [a for a in appointments if self._slot_matches(a, slot)]

        groups: dict[str, dict[str, Any]] = {}
        for appointment in appointments:
            group = groups.setdefault(appointment["住址"], {
                "住址": appointment["住址"],
                "住户": appointment["住户"],
                "关联老人ID": appointment["关联老人ID"],
                "即将入户": [],
                "已完成交接": [],
            })
            bucket = "已完成交接" if appointment["入户状态"] == ENTRY_HANDED else "即将入户"
            group[bucket].append(appointment)

        addresses = sorted(groups.values(), key=lambda item: item["住址"])
        for group in addresses:
            group["即将入户"].sort(key=lambda item: item["时段"])
            group["已完成交接"].sort(key=lambda item: item["时段"])
        return {
            "ok": True,
            "date": date,
            "slot": (slot or "").strip(),
            "addresses": addresses,
            "summary": {
                "预约总数": len(appointments),
                "即将入户": sum(len(group["即将入户"]) for group in addresses),
                "已完成交接": sum(len(group["已完成交接"]) for group in addresses),
            },
        }

    def get_receipt(self, receipt_no: str) -> dict[str, Any] | None:
        self._ensure_tables()
        for receipt in store.rows(RECEIPT_TABLE):
            if receipt.get("回执编号") == receipt_no:
                return receipt
        return None

    # ------------------------------------------------------------------
    # 领取 / 确认入户 / 改派 / 改约 / 收尾关单
    # ------------------------------------------------------------------

    def claim_task(self, clean_id: int, worker: str,
                   claim_time: str = "") -> dict[str, Any]:
        """清洁员领取自己负责的上门任务，拿到入户回执（接手待确认）。"""
        self._ensure_tables()
        clean = store.find("house_clean", clean_id)
        if clean is None:
            return {"ok": False, "message": f"清洁任务 {clean_id} 不存在或已归档"}
        if not str(clean.get("预约日期", "")).strip():
            return {"ok": False, "message": "该清洁任务未排定上门日期，不能领取"}
        if worker != str(clean.get("负责人", "")):
            return {"ok": False, "message": "清洁员只能领取自己负责的上门任务"}
        if str(clean.get("接手状态", "未接手")) != "未接手":
            return {"ok": False, "message": f"任务已被{clean.get('接手人', '')}接手"}

        receipts = store.rows(RECEIPT_TABLE)
        seq = sum(
            1 for receipt in receipts
            if receipt.get("任务模块") == "house_clean" and receipt.get("任务ID") == clean_id
        ) + 1
        receipt_no = f"RCPT-HOUS-{clean_id:04d}" + (f"-{seq}" if seq > 1 else "")
        receipt = {
            "id": _next_id(receipts),
            "回执编号": receipt_no,
            "任务模块": "house_clean",
            "任务ID": clean_id,
            "登记编号": clean.get("登记编号", ""),
            "领取人": worker,
            "状态": "待确认",
            "领取时间": claim_time or f"{clean.get('预约日期', '')} {clean.get('上门时段', '')}".strip(),
            "入户时间": "",
            "时段": clean.get("上门时段", ""),
        }
        receipts.append(receipt)
        clean["接手人"] = worker
        clean["接手状态"] = "接手待确认"
        clean["入户回执"] = receipt_no
        return {
            "ok": True,
            "message": f"{worker}已接手清洁任务{clean_id}，入户回执{receipt_no}待确认",
            "receipt": receipt,
            "entry": clean,
        }

    def confirm_entry(self, clean_id: int, worker: str,
                      entry_time: str = "") -> dict[str, Any]:
        """确认入户：只有当前负责人（且已领取）能确认，回执转为已入户。"""
        self._ensure_tables()
        clean = store.find("house_clean", clean_id)
        if clean is None:
            return {"ok": False, "message": f"清洁任务 {clean_id} 不存在或已归档"}
        if worker != str(clean.get("负责人", "")):
            reassigns = clean.get("改派记录", []) or []
            if any(record.get("前任") == worker for record in reassigns):
                return {"ok": False, "message": "改派后旧负责人不能继续确认入户"}
            return {"ok": False, "message": "只能由当前负责人确认入户"}
        if clean.get("入户状态") == ENTRY_HANDED:
            return {"ok": False, "message": "任务已完成入户交接"}
        if clean.get("接手状态") != "接手待确认" or clean.get("接手人") != worker:
            return {"ok": False, "message": "请先领取任务再确认入户"}

        slot = str(clean.get("上门时段", ""))
        clean["接手状态"] = "已接手"
        clean["入户状态"] = ENTRY_HANDED
        clean["实际入户人"] = worker
        clean["入户时间"] = entry_time or (
            f"{clean.get('预约日期', '')} {slot.split('-')[0]}".strip() if slot else
            str(clean.get("预约日期", ""))
        )
        clean["入户时段"] = slot
        receipt = self._receipt_of(clean)
        if receipt is not None:
            receipt["状态"] = "已入户"
            receipt["入户时间"] = clean["入户时间"]
            receipt["时段"] = slot
        return {
            "ok": True,
            "message": f"{worker}已确认入户，回执{clean.get('入户回执', '')}生效",
            "receipt": receipt,
            "entry": clean,
        }

    def reassign_task(self, clean_id: int, new_worker: str,
                      operator: str = "社区管家") -> dict[str, Any]:
        """管家改派：未确认的接手一并作废，旧负责人失去入户资格。"""
        self._ensure_tables()
        clean = store.find("house_clean", clean_id)
        if clean is None:
            return {"ok": False, "message": f"清洁任务 {clean_id} 不存在或已归档"}
        if clean.get("入户状态") == ENTRY_HANDED:
            return {"ok": False, "message": "任务已入户交接，不能改派"}
        old_worker = str(clean.get("负责人", ""))
        if new_worker == old_worker:
            return {"ok": False, "message": "改派对象与当前负责人相同"}

        voided_receipt = ""
        if clean.get("接手状态") == "接手待确认":
            receipt = self._receipt_of(clean)
            if receipt is not None:
                receipt["状态"] = "已作废"
                voided_receipt = receipt["回执编号"]
            clean["接手人"] = ""
            clean["接手状态"] = "未接手"
        clean.setdefault("改派记录", []).append(
            {"前任": old_worker, "接任": new_worker, "操作人": operator})
        clean["负责人"] = new_worker
        message = f"清洁任务{clean_id}已由{operator}改派：{old_worker}→{new_worker}"
        if voided_receipt:
            message += f"，旧回执{voided_receipt}已作废"
        return {
            "ok": True,
            "message": message,
            "voided_receipt": voided_receipt,
            "entry": clean,
        }

    def reschedule_task(self, clean_id: int, new_slot: str, receipt_no: str,
                        operator: str = "社区管家") -> dict[str, Any]:
        """改约上门时段：须关联有效入户回执，结果写回照护计划，原时段留痕可回查。"""
        self._ensure_tables()
        clean = store.find("house_clean", clean_id)
        if clean is None:
            return {"ok": False, "message": f"清洁任务 {clean_id} 不存在或已归档"}
        if not new_slot.strip():
            return {"ok": False, "message": "新时段不能为空"}
        current_no = str(clean.get("入户回执", ""))
        if not current_no:
            return {"ok": False, "message": "改约须先领取任务取得入户回执"}
        if receipt_no != current_no:
            return {"ok": False, "message": f"改约须关联当前入户回执{current_no}"}
        receipt = self._receipt_of(clean)
        if receipt is None or receipt.get("状态") == "已作废":
            return {"ok": False, "message": "入户回执已作废，改约须关联有效回执"}

        entered = clean.get("入户状态") == ENTRY_HANDED
        old_slot = str(clean.get("上门时段", ""))
        if old_slot == new_slot.strip():
            return {"ok": False, "message": "新旧时段相同，无需改约"}
        if not str(clean.get("原时段", "")).strip():
            clean["原时段"] = old_slot
        clean["上门时段"] = new_slot.strip()
        record = (
            f"{clean.get('预约日期', '')} {clean.get('登记编号', '')} 时段 "
            f"{old_slot}→{new_slot.strip()}（回执{receipt_no}，"
            f"{'已入户' if entered else '未入户'}，{operator}）"
        )
        clean.setdefault("改约记录", []).append(record)
        plan_update = ""
        plan_id = clean.get("关联照护计划ID")
        if plan_id not in (None, ""):
            plan = store.find("care_plan", int(plan_id))
            if plan is not None:
                plan.setdefault("改约记录", []).append(record)
                plan_update = f"照护计划{plan_id}已记录改约"
        return {
            "ok": True,
            "message": f"清洁任务{clean_id}已改约到{new_slot.strip()}，{plan_update or '无关联照护计划'}",
            "已入户": entered,
            "原时段": clean["原时段"],
            "新时段": new_slot.strip(),
            "plan_update": plan_update,
            "entry": clean,
        }

    def close_task(self, clean_id: int, worker: str, checklist: str = "",
                   close_time: str = "") -> dict[str, Any]:
        """收尾关单：已在户内的清洁由实际到场者结束后才能关单，并结算补洁排班。"""
        self._ensure_tables()
        clean = store.find("house_clean", clean_id)
        if clean is None:
            return {"ok": False, "message": f"清洁任务 {clean_id} 不存在或已归档"}
        if clean.get("入户状态") != ENTRY_HANDED:
            return {"ok": False, "message": "任务尚未入户交接，不能收尾关单"}
        if worker != str(clean.get("实际入户人", "")):
            return {"ok": False, "message": "已在户内的清洁须由实际到场者结束后才能关单"}
        if clean.get("清单回传") == "已回传":
            return {"ok": False, "message": "收尾清单已回传，请勿重复关单"}

        clean["收尾清单"] = checklist
        clean["清单回传"] = "已回传"
        clean["回传时间"] = close_time or (
            f"{clean.get('预约日期', '')} {clean.get('上门时段', '')}".strip())
        clean["status"] = "已确认"
        clean["pending"] = False
        settle = self._settle_supplements(clean)
        return {
            "ok": True,
            "message": f"清洁任务{clean_id}已由实际到场者{worker}收尾关单，收尾清单已回传",
            "entry": clean,
            "核减结果": settle,
        }

    # ------------------------------------------------------------------
    # 补洁授权与下午空档排班
    # ------------------------------------------------------------------

    def _settle_supplements(self, clean: dict[str, Any]) -> list[dict[str, Any]]:
        """上午收尾清单回传后：兑付等清单的排班、核减已兑付的补洁项目。"""
        results: list[dict[str, Any]] = []
        bookings = store.rows(BOOKING_TABLE)
        for auth in store.rows(AUTH_TABLE):
            if auth.get("关联上午单ID") != clean.get("id"):
                continue
            remaining = _remaining_items(auth.get("补洁项目", ""), clean.get("收尾清单", ""))
            linked = [b for b in bookings if b.get("授权ID") == auth.get("id")]
            if not linked:
                # 尚未排班：回答“上午清单补回后哪些项目仍要上门”
                results.append({
                    "授权ID": auth.get("id"), "住户": auth.get("住户", ""),
                    "结果": "待排班", "剩余项目": remaining,
                })
            for booking in linked:
                if booking.get("状态") == "待回传":
                    slot = self._find_slot(booking["人员"], booking["日期"], booking["时段"])
                    if slot is not None and slot.get("状态") == "空闲":
                        slot["状态"] = "已兑付"
                        booking["状态"] = "已兑付"
                        booking["剩余项目"] = "、".join(remaining)
                        auth["状态"] = "已排班"
                        results.append({
                            "授权ID": auth.get("id"), "住户": auth.get("住户", ""),
                            "结果": "已兑付", "剩余项目": remaining, "时段": booking["时段"],
                        })
                    else:
                        booking["状态"] = "已取消"
                        booking["取消原因"] = "回传旧单不能占走已经兑付的另一户时段"
                        results.append({
                            "授权ID": auth.get("id"), "住户": auth.get("住户", ""),
                            "结果": "已取消", "剩余项目": remaining,
                            "原因": booking["取消原因"],
                        })
                elif booking.get("状态") == "已兑付":
                    booking["剩余项目"] = "、".join(remaining)
                    results.append({
                        "授权ID": auth.get("id"), "住户": auth.get("住户", ""),
                        "结果": "已核减", "剩余项目": remaining, "时段": booking["时段"],
                    })
        return results

    def create_supplement_auth(self, elder_id: int, date: str, mode: str, items: str,
                               worker: str, morning_clean_id: int | None = None,
                               registrar: str = "社区管家") -> dict[str, Any]:
        """住户签下午补洁授权：可先预约到场核减，也可等上午清单签回后再发。"""
        self._ensure_tables()
        elder = store.find("elder", elder_id)
        if elder is None:
            return {"ok": False, "message": "老人档案不存在"}
        if mode not in AUTH_MODES:
            return {"ok": False, "message": f"授权模式须为 {' 或 '.join(AUTH_MODES)}"}
        if morning_clean_id is not None:
            clean = store.find("house_clean", morning_clean_id)
            if clean is None:
                return {"ok": False, "message": "关联的上午清洁单不存在"}
            if clean.get("关联老人ID") != elder_id:
                return {"ok": False, "message": "上午清洁单与授权住户不一致"}
        auths = store.rows(AUTH_TABLE)
        auth = {
            "id": _next_id(auths),
            "关联老人ID": elder_id,
            "住户": elder.get("姓名", ""),
            "住址": elder.get("居住地址", ""),
            "授权日期": date,
            "授权模式": mode,
            "补洁项目": items,
            "关联上午单ID": morning_clean_id,
            "指定人员": worker,
            "状态": "待排班",
            "登记人": registrar,
        }
        auths.append(auth)
        return {
            "ok": True,
            "message": f"已登记{elder.get('姓名', '')}的下午补洁授权（{mode}）",
            "auth": auth,
        }

    def book_supplement(self, auth_id: int, slot: str) -> dict[str, Any]:
        """用下午授权登记补洁排班：空档先兑付先得，等清单签回的授权先登记不占档。"""
        self._ensure_tables()
        auth = next((a for a in store.rows(AUTH_TABLE) if a.get("id") == auth_id), None)
        if auth is None:
            return {"ok": False, "message": f"补洁授权 {auth_id} 不存在"}
        if auth.get("状态") not in ("待排班", "已核准"):
            return {"ok": False, "message": "授权已排班或已关闭，不能重复登记"}
        worker = str(auth.get("指定人员", ""))
        date = str(auth.get("授权日期", ""))
        slot_row = self._find_slot(worker, date, slot)
        if slot_row is None:
            return {"ok": False, "message": f"{worker}在{date}没有{slot}这个空档"}

        morning = None
        if auth.get("关联上午单ID") not in (None, ""):
            morning = store.find("house_clean", int(auth["关联上午单ID"]))
        checklist_back = bool(morning and morning.get("清单回传") == "已回传")
        bookings = store.rows(BOOKING_TABLE)
        booking = {
            "id": _next_id(bookings),
            "授权ID": auth["id"],
            "住户": auth.get("住户", ""),
            "住址": auth.get("住址", ""),
            "关联老人ID": auth.get("关联老人ID"),
            "人员": worker,
            "日期": date,
            "时段": slot,
        }

        if auth.get("授权模式") == "等清单签回" and not checklist_back:
            # 上午收尾清单未回传：先登记待回传，不占空档，签回后再发补洁任务
            booking["状态"] = "待回传"
            booking["剩余项目"] = auth.get("补洁项目", "")
            bookings.append(booking)
            return {
                "ok": True,
                "message": "上午收尾清单未回传，已登记待回传，签回后再发补洁任务",
                "booking": booking,
            }

        if slot_row.get("状态") != "空闲":
            return {"ok": False, "message": f"{slot}空档已被另一户兑付"}

        remaining = auth.get("补洁项目", "")
        if morning is not None and checklist_back:
            remaining = "、".join(
                _remaining_items(auth.get("补洁项目", ""), morning.get("收尾清单", "")))
        slot_row["状态"] = "已兑付"
        booking["状态"] = "已兑付"
        booking["剩余项目"] = remaining
        bookings.append(booking)
        auth["状态"] = "已排班"
        return {
            "ok": True,
            "message": f"{worker}的{date} {slot}空档已兑付给{auth.get('住户', '')}",
            "booking": booking,
        }

    def supplement_board(self, date: str) -> dict[str, Any]:
        """补洁看板：当天的授权、排班和空档占用情况。"""
        self._ensure_tables()
        return {
            "ok": True,
            "date": date,
            "auths": [a for a in store.rows(AUTH_TABLE) if a.get("授权日期") == date],
            "bookings": [b for b in store.rows(BOOKING_TABLE) if b.get("日期") == date],
            "slots": [s for s in store.rows(SLOT_TABLE) if s.get("日期") == date],
        }


visit_desk_service = VisitDeskService()
