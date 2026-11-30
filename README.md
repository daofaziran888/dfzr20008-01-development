# 社区居家养老管理平台

社区管家、护理员和健康管理师共同管理老人档案、照护计划与上门服务，确保每一位老人在家就能获得定制化的日常照料。

这是一个前后端分离的管理平台：前端 Vue 3 + Vite + TypeScript，后端 FastAPI（Python）。
两边各自独立启动，前端 dev server 已关掉自动打开页面，启动后按终端打印的地址手工打开。

## 目录结构

```text
.
├── frontend/                 Vue 3 + Vite + TypeScript 前端
│   ├── src/views/WorkbenchView.vue|tsx  全部模块共享工作台
│   ├── src/views/VisitDeskView.vue      上门协调台（当天预约入户交接）
│   ├── src/data/modules.ts              18个业务模块配置
│   ├── src/domain/visit_desk.ts         协调台纯前端业务规则
│   ├── src/api/              统一请求封装
│   └── vite.config.ts        dev server 配置（open: false）
├── backend/                  FastAPI（Python） 后端
│   ├── app/routers/resource.py  通用查询/导出/登记/动作接口
│   ├── app/routers/visit_desk.py 上门协调台接口
│   ├── app/services/<key>.py    每个模块独立领域逻辑
│   ├── app/services/visit_desk.py 协调台领域逻辑（交接/改派/改约/补洁）
│   ├── app/services/base.py     共享服务骨架
│   └── app/store.py          内存数据仓库与示例数据
├── .gitignore
└── docker-compose.yml
```

## 启动

### 后端

```bash
cd backend
python3 -m venv .venv && .venv/bin/pip install -r requirements.txt
./run.sh
```

健康检查：`curl http://127.0.0.1:8000/api/health`

### 前端

```bash
cd frontend
npm ci
npm run dev
```

前端默认监听 `http://127.0.0.1:5173/`，dev server 不会自动打开浏览器，
需要自己访问。`/api` 由 vite 代理到后端 `http://127.0.0.1:8000`。

## 业务模块

| 模块 | 目录 | 业务对象 | 主要字段 |
| --- | --- | --- | --- |
| 老人档案 | `elder` | 服务对象 | 姓名、身份证号、居住地址 |
| 健康档案 | `health_file` | 健康记录 | 基础疾病、过敏史、用药情况 |
| 照护计划 | `care_plan` | 照护方案 | 照护等级、服务项目、执行周期 |
| 上门探访 | `home_visit` | 探访记录 | 探访日期、精神状态、生活自理 |
| 助餐配送 | `meal_deliver` | 配送单 | 餐食类型、禁忌备注、配送地址 |
| 居家清洁 | `house_clean` | 清洁任务 | 清洁项目、服务时长、清洁用品 |
| 用药提醒 | `medicine_rem` | 提醒记录 | 药品名称、服用时间、用量 |
| 康复训练 | `rehab_train` | 训练计划 | 训练项目、训练频次、指导人员 |
| 定期体检 | `health_check` | 体检记录 | 体检日期、体检机构、主要发现 |
| 紧急救助 | `emer_rescue` | 救助记录 | 求助时间、求助方式、响应时长 |
| 志愿者调配 | `volunteer` | 志愿者 | 志愿者姓名、特长方向、可服务时段 |
| 文娱活动 | `activity_org` | 活动安排 | 活动主题、活动日期、参与人数 |
| 辅具管理 | `device_mgr` | 辅具设备 | 设备名称、设备型号、使用对象 |
| 心理关怀 | `mental_care` | 关怀记录 | 对象、评估工具、主要情绪 |
| 家属通知 | `family_notify` | 通知记录 | 通知事项、家属联系、通知方式 |
| 服务评价 | `service_eval` | 评价记录 | 评价对象、服务项、评分 |
| 机构对接 | `agency_link` | 对接记录 | 对接机构、对接事项、经办人员 |
| 经费使用 | `fund_use` | 支出记录 | 支出项目、金额、支出日期 |

## 上门协调台

`/visit-desk` 是当天的上门协调台，补齐了居家清洁的入户交接视图：

- 按住址呈现当天预约（上门探访 + 居家清洁），分列「即将入户」和「已完成交接」的住户。
- 清洁员只能领取自己负责的上门任务，领取后拿到入户回执（接手待确认），确认入户后回执生效。
- 管家可改派、改约：改派后旧负责人不能继续确认入户；改约须关联有效入户回执，
  结果写回照护计划的 `改约记录`，已入户记录仍按原时段可回查。
- 已在户内的清洁由实际到场者收尾关单，收尾清单回传后结算下午补洁排班。
- 下午补洁授权支持「先预约核减」和「等清单签回」两种模式；空档先兑付先得，
  回传旧单不能占走已经兑付的另一户时段。

接口前缀 `/api/visit-desk`（协调台不是第 19 个业务模块，授权/排班/回执放在 `desk_*` 内部表）：

| 接口 | 说明 |
| --- | --- |
| `GET /api/visit-desk?date=&slot=` | 当天协调台视图，可按当前/原时段回查 |
| `GET /api/visit-desk/supplements?date=` | 补洁看板：授权、排班、空档占用 |
| `GET /api/visit-desk/receipts/{回执编号}` | 入户回执查询 |
| `POST /api/visit-desk/claim` | 领取任务，拿到入户回执 |
| `POST /api/visit-desk/confirm-entry` | 确认入户，回执生效 |
| `POST /api/visit-desk/reassign` | 管家改派，未确认接手作废 |
| `POST /api/visit-desk/reschedule` | 改约时段，关联回执并写回照护计划 |
| `POST /api/visit-desk/close` | 实际到场者收尾关单，回传清单 |
| `POST /api/visit-desk/supplement-auth` | 登记下午补洁授权 |
| `POST /api/visit-desk/book-supplement` | 用授权登记补洁排班 |

## 约定

- 全部模块共享`frontend/src/views/WorkbenchView.vue|tsx`和一套资源路由。
- 每个模块仍保留独立`backend/app/services/<模块>.py`；纯前端保留
  `frontend/src/domain/<模块>.ts`，用于承载各模块的业务规则。
- 列表接口统一返回 `{ items, total, page, size }`，动作接口统一返回 `{ ok, message }`。
- 状态流转只允许在 `app/services` 里改，路由层不做业务判断。

