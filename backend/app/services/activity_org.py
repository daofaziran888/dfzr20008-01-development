"""__NAME__领域服务：字段、状态和动作来自业务配置，数据处理骨架由基类复用。"""
from __future__ import annotations

from app.services.base import BaseModuleService


class ActivityOrgService(BaseModuleService):
    MODULE = "activity_org"
    ENTITY = "活动安排"
    OPERATION_TERM = "发起活动"
    LIST_FIELDS = ["活动主题", "活动日期", "参与人数", "活动场地", "登记编号", "负责人", "生效版本", "备注说明"]
    REQUIRED_FIELDS = ["活动主题", "活动日期", "参与人数"]
    STATUS_ORDER = ["草稿", "待确认", "已确认", "已撤回"]
    ACTION_RULES = {"发起活动": "已确认", "提交确认": "待确认", "撤回记录": "已撤回"}
    NEGATIVE_ACTIONS = []
