"""__NAME__领域服务：字段、状态和动作来自业务配置，数据处理骨架由基类复用。"""
from __future__ import annotations

from app.services.base import BaseModuleService


class ElderService(BaseModuleService):
    MODULE = "elder"
    ENTITY = "服务对象"
    OPERATION_TERM = "建档登记"
    LIST_FIELDS = ["姓名", "身份证号", "居住地址", "紧急联系", "登记编号", "负责人", "生效版本", "备注说明"]
    REQUIRED_FIELDS = ["姓名", "身份证号", "居住地址"]
    STATUS_ORDER = ["草稿", "待确认", "已确认", "已撤回"]
    ACTION_RULES = {"建档登记": "已确认", "提交确认": "待确认", "撤回记录": "已撤回"}
    NEGATIVE_ACTIONS = []
