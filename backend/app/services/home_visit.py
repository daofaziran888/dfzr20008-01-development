"""__NAME__领域服务：字段、状态和动作来自业务配置，数据处理骨架由基类复用。"""
from __future__ import annotations

from app.services.base import BaseModuleService


class HomeVisitService(BaseModuleService):
    MODULE = "home_visit"
    ENTITY = "探访记录"
    OPERATION_TERM = "登记探访"
    LIST_FIELDS = ["探访日期", "精神状态", "生活自理", "异常体征", "登记编号", "负责人", "生效版本", "备注说明"]
    REQUIRED_FIELDS = ["探访日期", "精神状态", "生活自理"]
    STATUS_ORDER = ["草稿", "待确认", "已确认", "已撤回"]
    ACTION_RULES = {"登记探访": "已确认", "提交确认": "待确认", "撤回记录": "已撤回"}
    NEGATIVE_ACTIONS = []
