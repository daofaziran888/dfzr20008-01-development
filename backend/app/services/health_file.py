"""__NAME__领域服务：字段、状态和动作来自业务配置，数据处理骨架由基类复用。"""
from __future__ import annotations

from app.services.base import BaseModuleService


class HealthFileService(BaseModuleService):
    MODULE = "health_file"
    ENTITY = "健康记录"
    OPERATION_TERM = "更新档案"
    LIST_FIELDS = ["基础疾病", "过敏史", "用药情况", "血压记录", "登记编号", "负责人", "生效版本", "备注说明"]
    REQUIRED_FIELDS = ["基础疾病", "过敏史", "用药情况"]
    STATUS_ORDER = ["草稿", "待确认", "已确认", "已撤回"]
    ACTION_RULES = {"更新档案": "已确认", "提交确认": "待确认", "撤回记录": "已撤回"}
    NEGATIVE_ACTIONS = []
