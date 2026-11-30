"""业务路由汇总：所有模块共用一套资源路由，由领域服务完成分派。"""
from __future__ import annotations

from app.routers import business, resource, visit_desk

# visit_desk 必须排在 resource 之前：/api/visit-desk 是固定前缀，
# 若先注册 /api/{module}，协调台请求会被当成模块 key 抢走。
ROUTERS = [visit_desk, resource, business]
