"""测试配置和共享 fixtures。"""
from __future__ import annotations

import pytest
from fastapi.testclient import TestClient

from app.main import app
from app.store import store
from app.seed import SEED_ROWS


@pytest.fixture
def client():
    """FastAPI 测试客户端。"""
    return TestClient(app)


@pytest.fixture
def seed_store():
    """每次测试前重置 seed 数据。"""
    store._tables = {
        name: [dict(row) for row in rows]
        for name, rows in SEED_ROWS.items()
    }
    return store