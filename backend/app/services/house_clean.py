"""__NAME__领域服务：字段、状态和动作来自业务配置，数据处理骨架由基类复用。"""
from __future__ import annotations

from app.services.base import BaseModuleService


class HouseCleanService(BaseModuleService):
    MODULE = "house_clean"
    ENTITY = "清洁任务"
    OPERATION_TERM = "完工登记"
    LIST_FIELDS = ["清洁项目", "服务时长", "清洁用品", "满意度", "登记编号", "负责人", "生效版本", "备注说明"]
    REQUIRED_FIELDS = ["清洁项目", "服务时长", "清洁用品"]
    STATUS_ORDER = ["草稿", "待确认", "已确认", "已撤回"]
    ACTION_RULES = {"完工登记": "已确认", "提交确认": "待确认", "撤回记录": "已撤回"}
    NEGATIVE_ACTIONS = []
