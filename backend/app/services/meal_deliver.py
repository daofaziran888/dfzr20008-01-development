"""__NAME__领域服务：字段、状态和动作来自业务配置，数据处理骨架由基类复用。"""
from __future__ import annotations

from app.services.base import BaseModuleService


class MealDeliverService(BaseModuleService):
    MODULE = "meal_deliver"
    ENTITY = "配送单"
    OPERATION_TERM = "确认配送"
    LIST_FIELDS = ["餐食类型", "禁忌备注", "配送地址", "送达时间", "登记编号", "负责人", "生效版本", "备注说明"]
    REQUIRED_FIELDS = ["餐食类型", "禁忌备注", "配送地址"]
    STATUS_ORDER = ["草稿", "待确认", "已确认", "已撤回"]
    ACTION_RULES = {"确认配送": "已确认", "提交确认": "待确认", "撤回记录": "已撤回"}
    NEGATIVE_ACTIONS = []
