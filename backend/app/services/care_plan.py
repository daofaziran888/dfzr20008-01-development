"""__NAME__领域服务：字段、状态和动作来自业务配置，数据处理骨架由基类复用。"""
from __future__ import annotations

from app.services.base import BaseModuleService


class CarePlanService(BaseModuleService):
    MODULE = "care_plan"
    ENTITY = "照护方案"
    OPERATION_TERM = "排定计划"
    LIST_FIELDS = ["照护等级", "服务项目", "执行周期", "责任人", "登记编号", "负责人", "生效版本", "备注说明"]
    REQUIRED_FIELDS = ["照护等级", "服务项目", "执行周期"]
    STATUS_ORDER = ["草稿", "待确认", "已确认", "已撤回"]
    ACTION_RULES = {"排定计划": "已确认", "提交确认": "待确认", "撤回记录": "已撤回"}
    NEGATIVE_ACTIONS = []
