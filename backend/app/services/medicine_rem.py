"""__NAME__领域服务：字段、状态和动作来自业务配置，数据处理骨架由基类复用。"""
from __future__ import annotations

from app.services.base import BaseModuleService


class MedicineRemService(BaseModuleService):
    MODULE = "medicine_rem"
    ENTITY = "提醒记录"
    OPERATION_TERM = "设置提醒"
    LIST_FIELDS = ["药品名称", "服用时间", "用量", "提醒方式", "登记编号", "负责人", "生效版本", "备注说明"]
    REQUIRED_FIELDS = ["药品名称", "服用时间", "用量"]
    STATUS_ORDER = ["草稿", "待确认", "已确认", "已撤回"]
    ACTION_RULES = {"设置提醒": "已确认", "提交确认": "待确认", "撤回记录": "已撤回"}
    NEGATIVE_ACTIONS = []
