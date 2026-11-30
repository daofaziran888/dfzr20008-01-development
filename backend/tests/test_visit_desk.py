"""上门协调台：当天预约入户交接视图与清洁任务接手/改派/改约/补洁排班测试。

场景主线（种子数据）：
- 2026-11-30 王秀英家（朝阳区安贞路8号502室）上午两张预约：
  HOME-0013 护理员-张探访（已交接），HOUS-0006 清洁员-王入户（未交接）。
- 赵美兰家 HOUS-0007 清洁员-王上午已实际入户，待她亲自收尾。
- 替岗-刘下午只有 14:00-16:00 一个空档；王秀英家补洁授权（等清单签回）
  与周桂花家已核准服务争同一空档。
"""
from __future__ import annotations

DESK_DATE = "2026-11-30"
ADDR_WANG = "朝阳区安贞路8号502室"   # 王秀英（老人2）
ADDR_ZHAO = "西城区金融街16号805室"  # 赵美兰（老人4）
PM_SLOT = "14:00-16:00"


def _desk(client, **params):
    resp = client.get("/api/visit-desk", params={"date": DESK_DATE, **params})
    assert resp.status_code == 200
    return resp.json()


def _group(data, addr):
    for group in data["addresses"]:
        if group["住址"] == addr:
            return group
    raise AssertionError(f"协调台缺少住址 {addr}")


def _enter_and_close_morning(client, checklist):
    """清洁员-王领取、确认入户并收尾关单 HOUS-0006，回传收尾清单。"""
    assert client.post("/api/visit-desk/claim",
                       params={"clean_id": 6, "worker": "清洁员-王"}).json()["ok"] is True
    assert client.post("/api/visit-desk/confirm-entry",
                       params={"clean_id": 6, "worker": "清洁员-王"}).json()["ok"] is True
    return client.post("/api/visit-desk/close", params={
        "clean_id": 6, "worker": "清洁员-王", "checklist": checklist})


class TestDailyDesk:
    """协调台按住址呈现当天预约，分列即将入户与已完成交接。"""

    def test_addresses_group_same_day_appointments(self, client, seed_store):
        data = _desk(client)
        assert data["ok"] is True
        # 同一户上午两张预约：一张护理员探访，随后一张清洁员入户
        wang = _group(data, ADDR_WANG)
        assert wang["住户"] == "王秀英"
        upcoming = {(a["module"], a["id"]) for a in wang["即将入户"]}
        handed = {(a["module"], a["id"]) for a in wang["已完成交接"]}
        assert ("house_clean", 6) in upcoming
        assert ("home_visit", 13) in handed
        # 已完成交接的住户：赵美兰家上午单已入户
        zhao = _group(data, ADDR_ZHAO)
        assert ("house_clean", 7) in {(a["module"], a["id"]) for a in zhao["已完成交接"]}
        assert data["summary"]["预约总数"] >= 3
        assert data["summary"]["即将入户"] >= 1
        assert data["summary"]["已完成交接"] >= 2

    def test_adjacent_orders_keep_separate_handover(self, client, seed_store):
        """同一户的两张相邻上门单分别保留已交接和未交接结果。"""
        client.post("/api/visit-desk/claim", params={"clean_id": 6, "worker": "清洁员-王"})
        client.post("/api/visit-desk/confirm-entry",
                    params={"clean_id": 6, "worker": "清洁员-王"})
        wang = _group(_desk(client), ADDR_WANG)
        handed = {(a["module"], a["id"]): a for a in wang["已完成交接"]}
        # 清洁单交接后，探访单仍是独立的一条已交接记录
        assert ("home_visit", 13) in handed
        assert ("house_clean", 6) in handed
        assert handed[("home_visit", 13)]["入户回执"] == "RCPT-HOME-0013"
        assert handed[("house_clean", 6)]["入户回执"].startswith("RCPT-HOUS-0006")
        assert handed[("home_visit", 13)]["实际入户人"] == "护理员-张"
        assert handed[("house_clean", 6)]["实际入户人"] == "清洁员-王"
        assert not wang["即将入户"]


class TestClaimAndEntry:
    """领取与确认入户的资格控制。"""

    def test_cleaner_can_only_claim_own_task(self, client, seed_store):
        resp = client.post("/api/visit-desk/claim",
                           params={"clean_id": 6, "worker": "清洁员-李"})
        data = resp.json()
        assert data["ok"] is False
        assert "自己负责" in data["message"]

    def test_claim_issues_pending_receipt(self, client, seed_store):
        resp = client.post("/api/visit-desk/claim",
                           params={"clean_id": 6, "worker": "清洁员-王"})
        data = resp.json()
        assert data["ok"] is True
        receipt = data["receipt"]
        assert receipt["回执编号"] == "RCPT-HOUS-0006"
        assert receipt["状态"] == "待确认"
        assert data["entry"]["接手状态"] == "接手待确认"
        # 回执可按编号回查
        resp2 = client.get(f"/api/visit-desk/receipts/{receipt['回执编号']}")
        assert resp2.json()["receipt"]["领取人"] == "清洁员-王"

    def test_confirm_entry_hands_over(self, client, seed_store):
        client.post("/api/visit-desk/claim", params={"clean_id": 6, "worker": "清洁员-王"})
        resp = client.post("/api/visit-desk/confirm-entry",
                           params={"clean_id": 6, "worker": "清洁员-王"})
        data = resp.json()
        assert data["ok"] is True
        assert data["entry"]["入户状态"] == "已交接"
        assert data["entry"]["实际入户人"] == "清洁员-王"
        assert data["receipt"]["状态"] == "已入户"

    def test_confirm_without_claim_rejected(self, client, seed_store):
        resp = client.post("/api/visit-desk/confirm-entry",
                           params={"clean_id": 6, "worker": "清洁员-王"})
        assert resp.json()["ok"] is False


class TestReassignAndReschedule:
    """改派与改约：接手资格、回执关联、计划留痕、原时段回查。"""

    def test_old_owner_cannot_confirm_after_reassign(self, client, seed_store):
        # 清洁员提交接手尚未确认，管家改派
        client.post("/api/visit-desk/claim", params={"clean_id": 6, "worker": "清洁员-王"})
        resp = client.post("/api/visit-desk/reassign", params={
            "clean_id": 6, "new_worker": "清洁员-李", "operator": "李管家"})
        data = resp.json()
        assert data["ok"] is True
        assert data["voided_receipt"] == "RCPT-HOUS-0006"
        # 改派后旧负责人不能继续确认入户
        resp2 = client.post("/api/visit-desk/confirm-entry",
                            params={"clean_id": 6, "worker": "清洁员-王"})
        assert resp2.json()["ok"] is False
        assert "旧负责人" in resp2.json()["message"]

    def test_reschedule_requires_valid_receipt(self, client, seed_store):
        # 未领取任务、没有回执时不能改约
        resp = client.post("/api/visit-desk/reschedule", params={
            "clean_id": 6, "new_slot": "10:30-12:30", "receipt_no": "RCPT-HOUS-0006"})
        assert resp.json()["ok"] is False
        # 回执编号不符也不能改约
        client.post("/api/visit-desk/claim", params={"clean_id": 6, "worker": "清洁员-王"})
        resp2 = client.post("/api/visit-desk/reschedule", params={
            "clean_id": 6, "new_slot": "10:30-12:30", "receipt_no": "RCPT-XXXX"})
        assert resp2.json()["ok"] is False

    def test_reassign_and_reschedule_recorded_on_plan(self, client, seed_store):
        """同一户前后两次上门：领取上午清洁任务时改派改约，分别核对两张单、
        接手人入户资格和计划里的改约结果。"""
        # 清洁员提交接手尚未确认，管家同时改派并改约上门时段
        client.post("/api/visit-desk/claim", params={"clean_id": 6, "worker": "清洁员-王"})
        client.post("/api/visit-desk/reassign", params={
            "clean_id": 6, "new_worker": "清洁员-李", "operator": "李管家"})
        client.post("/api/visit-desk/claim", params={"clean_id": 6, "worker": "清洁员-李"})
        resp = client.post("/api/visit-desk/reschedule", params={
            "clean_id": 6, "new_slot": "10:30-12:30",
            "receipt_no": "RCPT-HOUS-0006-2", "operator": "李管家"})
        data = resp.json()
        assert data["ok"] is True
        assert data["已入户"] is False
        assert data["原时段"] == "09:30-11:30"
        # 协调台上两张上门单分别保留，清洁单时段已改约
        wang = _group(_desk(client), ADDR_WANG)
        assert len(wang["即将入户"]) == 1
        assert len(wang["已完成交接"]) == 1
        clean_appt = wang["即将入户"][0]
        assert clean_appt["时段"] == "10:30-12:30"
        assert clean_appt["原时段"] == "09:30-11:30"
        assert clean_appt["负责人"] == "清洁员-李"
        # 接手人的入户资格：旧负责人不行，新负责人可以
        assert client.post("/api/visit-desk/confirm-entry", params={
            "clean_id": 6, "worker": "清洁员-王"}).json()["ok"] is False
        assert client.post("/api/visit-desk/confirm-entry", params={
            "clean_id": 6, "worker": "清洁员-李"}).json()["ok"] is True
        # 计划里的改约结果
        plan = client.get("/api/care_plan/2").json()
        assert any("09:30-11:30→10:30-12:30" in rec and "RCPT-HOUS-0006-2" in rec
                   for rec in plan["改约记录"])

    def test_entered_record_searchable_by_original_slot(self, client, seed_store):
        """当天改约后，已入户的记录仍按原时段可回查。"""
        resp = client.post("/api/visit-desk/reschedule", params={
            "clean_id": 7, "new_slot": "15:00-17:00", "receipt_no": "RCPT-HOUS-0007"})
        data = resp.json()
        assert data["ok"] is True
        assert data["已入户"] is True
        # 按原时段回查仍能找到这单已入户记录
        zhao = _group(_desk(client, slot="08:00-10:00"), ADDR_ZHAO)
        matched = [a for a in zhao["已完成交接"] if a["id"] == 7]
        assert len(matched) == 1
        assert matched[0]["时段"] == "15:00-17:00"
        assert matched[0]["原时段"] == "08:00-10:00"
        assert matched[0]["实际入户人"] == "清洁员-王"


class TestCloseOrder:
    """收尾关单：已在户内的清洁由实际到场者结束后才能关单。"""

    def test_only_actual_arriver_closes(self, client, seed_store):
        # 别人不能替她收尾
        resp = client.post("/api/visit-desk/close", params={
            "clean_id": 7, "worker": "清洁员-李", "checklist": "全屋清洁"})
        assert resp.json()["ok"] is False
        assert "实际到场者" in resp.json()["message"]
        # 清洁员-王上午已实际入户，这一单由她亲自收尾
        resp2 = client.post("/api/visit-desk/close", params={
            "clean_id": 7, "worker": "清洁员-王", "checklist": "地面、厨房"})
        data = resp2.json()
        assert data["ok"] is True
        assert data["entry"]["status"] == "已确认"
        assert data["entry"]["清单回传"] == "已回传"
        assert data["entry"]["收尾清单"] == "地面、厨房"

    def test_unentered_task_cannot_close(self, client, seed_store):
        resp = client.post("/api/visit-desk/close", params={
            "clean_id": 6, "worker": "清洁员-王"})
        assert resp.json()["ok"] is False


class TestSupplementScheduling:
    """下午补洁：授权、空档竞争、清单回传核减。"""

    def test_wait_checklist_booking_registered_without_slot(self, client, seed_store):
        """上午收尾清单还没回传时，替岗人员用下午授权登记补洁排班，先不占空档。"""
        resp = client.post("/api/visit-desk/book-supplement",
                           params={"auth_id": 1, "slot": PM_SLOT})
        data = resp.json()
        assert data["ok"] is True
        assert data["booking"]["状态"] == "待回传"
        board = client.get("/api/visit-desk/supplements",
                           params={"date": DESK_DATE}).json()
        slot = [s for s in board["slots"] if s["时段"] == PM_SLOT][0]
        assert slot["状态"] == "空闲"

    def test_other_household_redeems_slot_first(self, client, seed_store):
        """两户争同一空档：另一户先兑付；上午清单补回后旧单不能占走已兑付时段。"""
        # 替岗人员登记王秀英家的补洁（等清单签回），另一户同时申请同一空档
        client.post("/api/visit-desk/book-supplement",
                    params={"auth_id": 1, "slot": PM_SLOT})
        resp = client.post("/api/visit-desk/book-supplement",
                           params={"auth_id": 2, "slot": PM_SLOT})
        data = resp.json()
        assert data["ok"] is True
        assert data["booking"]["状态"] == "已兑付"
        assert data["booking"]["住户"] == "周桂花"
        # 上午清单补回：回传旧单不能占走已经兑付的另一户时段
        resp2 = _enter_and_close_morning(client, "厨房深度清洁")
        settle = {s["授权ID"]: s for s in resp2.json()["核减结果"]}
        cancelled = settle[1]
        assert cancelled["结果"] == "已取消"
        assert "不能占走" in cancelled["原因"]
        # 上午清单补回后哪些项目仍要上门
        assert cancelled["剩余项目"] == ["卫生间消毒", "卧室除尘"]
        # 周桂花家的下午预约不受影响
        board = client.get("/api/visit-desk/supplements",
                           params={"date": DESK_DATE}).json()
        booking2 = [b for b in board["bookings"] if b["授权ID"] == 2][0]
        assert booking2["状态"] == "已兑付"
        slot = [s for s in board["slots"] if s["时段"] == PM_SLOT][0]
        assert slot["状态"] == "已兑付"

    def test_book_first_mode_wins_slot(self, client, seed_store):
        """住户允许先预约补洁、到场时再核减上午做完的部分。"""
        resp = client.post("/api/visit-desk/supplement-auth", params={
            "elder_id": 2, "date": DESK_DATE, "mode": "先预约核减",
            "items": "厨房深度清洁、卫生间消毒、卧室除尘",
            "worker": "替岗-刘", "morning_clean_id": 6})
        auth_id = resp.json()["auth"]["id"]
        # 先预约直接兑付空档
        resp2 = client.post("/api/visit-desk/book-supplement",
                            params={"auth_id": auth_id, "slot": PM_SLOT})
        assert resp2.json()["booking"]["状态"] == "已兑付"
        # 另一户已核准服务再申请同一空档被拒
        resp3 = client.post("/api/visit-desk/book-supplement",
                            params={"auth_id": 2, "slot": PM_SLOT})
        assert resp3.json()["ok"] is False
        # 上午清单补回后核减：上午做完的部分从补洁项目里去掉
        resp4 = _enter_and_close_morning(client, "厨房深度清洁、卧室除尘")
        settle = {s["授权ID"]: s for s in resp4.json()["核减结果"]}
        deducted = settle[auth_id]
        assert deducted["结果"] == "已核减"
        assert deducted["剩余项目"] == ["卫生间消毒"]

    def test_wait_checklist_redeemed_when_slot_free(self, client, seed_store):
        """等清单签回的授权：上午清单补回且空档仍空闲时，补洁任务才发出。"""
        client.post("/api/visit-desk/book-supplement",
                    params={"auth_id": 1, "slot": PM_SLOT})
        resp = _enter_and_close_morning(client, "厨房深度清洁")
        settle = {s["授权ID"]: s for s in resp.json()["核减结果"]}
        redeemed = settle[1]
        assert redeemed["结果"] == "已兑付"
        assert redeemed["剩余项目"] == ["卫生间消毒", "卧室除尘"]
        board = client.get("/api/visit-desk/supplements",
                           params={"date": DESK_DATE}).json()
        slot = [s for s in board["slots"] if s["时段"] == PM_SLOT][0]
        assert slot["状态"] == "已兑付"

    def test_supplement_auth_validation(self, client, seed_store):
        # 授权模式只接受两种
        resp = client.post("/api/visit-desk/supplement-auth", params={
            "elder_id": 2, "date": DESK_DATE, "mode": "随便",
            "items": "厨房", "worker": "替岗-刘"})
        assert resp.json()["ok"] is False
        # 上午清洁单必须与授权住户一致
        resp2 = client.post("/api/visit-desk/supplement-auth", params={
            "elder_id": 6, "date": DESK_DATE, "mode": "等清单签回",
            "items": "厨房", "worker": "替岗-刘", "morning_clean_id": 6})
        assert resp2.json()["ok"] is False
