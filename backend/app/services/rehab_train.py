"""__NAME__领域服务：字段、状态和动作来自业务配置，数据处理骨架由基类复用。"""
from __future__ import annotations

from app.services.base import BaseModuleService


class RehabTrainService(BaseModuleService):
    MODULE = "rehab_train"
    ENTITY = "训练计划"
    OPERATION_TERM = "排定训练"
    LIST_FIELDS = ["训练项目", "训练频次", "指导人员", "进展评估", "登记编号", "负责人", "生效版本", "备注说明"]
    REQUIRED_FIELDS = ["训练项目", "训练频次", "指导人员"]
    STATUS_ORDER = ["草稿", "待确认", "已确认", "已撤回"]
    ACTION_RULES = {"排定训练": "已确认", "提交确认": "待确认", "撤回记录": "已撤回"}
    NEGATIVE_ACTIONS = []
