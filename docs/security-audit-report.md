# QuantMind AI 代码安全审查报告

**审查日期：** 2026-08-02  
**审查范围：** 后端 Python、前端 Vue/JS、Worker、Docker、Nginx、Shell 脚本、配置文件  
**审查方式：** 自动化代码扫描 + 人工审查

---

## 总览统计

| 严重程度 | 数量 |
|---------|------|
| 严重 | 8 |
| 高 | 18 |
| 中 | 20 |
| 低 | 12 |
| **合计** | **58** |

---

## 一、严重级别问题（8项）

### S1. 所有 API 端点完全无认证/授权机制

- **文件：** `backend/app/main.py`、`backend/app/api/v1/` 全部路由文件
- **描述：** 整个后端没有任何认证中间件（无 JWT、OAuth2、API Key）。Grep 搜索 `auth`、`Bearer`、`JWT`、`get_current_user` 均无匹配。所有 API 完全暴露，包括：
  - 创建/删除 AI 渠道（含 API Key 管理）
  - 触发飞书通知发送
  - 执行回测和策略评分
  - AI 分析接口（消耗 API 额度）
- **影响：** 任何人可无限制操作全部功能，包括读取/修改 AI API Key、触发任意通知、消耗 AI 调用配额

### S2. 数据库使用弱密码（用户名=密码）

- **文件：** `backend/.env` 第7-8行、`backend/.env.example` 第5-6行、`.env` 第7-8行、`.env.example` 第7-8行
- **代码：**
  ```
  POSTGRES_USER=quantmind
  POSTGRES_PASSWORD=quantmind
  ```
- **描述：** 数据库用户名和密码完全相同，且为项目名称，极易被猜测

### S3. PostgreSQL 端口直接暴露到宿主机

- **文件：** `docker-compose.yml` 第12-13行
- **代码：**
  ```yaml
  ports:
    - "5432:5432"
  ```
- **描述：** 数据库端口映射到宿主机，外部网络可直接访问。应移除端口暴露，仅保留内部网络通信

### S4. Redis 端口暴露且无认证

- **文件：** `docker-compose.yml` 第38-39行
- **代码：**
  ```yaml
  command: redis-server --appendonly yes
  ports:
    - "6379:6379"
  ```
- **描述：** Redis 未配置 `requirepass`，端口直接暴露。任何人可连接 Redis 读取/修改任务队列和缓存

### S5. Nginx 无 SSL/TLS 配置，所有流量明文传输

- **文件：** `nginx/default.conf` 第2行、`nginx/nginx.conf` 第19行
- **描述：** 仅监听 80 端口（HTTP），未配置 HTTPS。API Key、用户数据等敏感信息在网络中明文传输，可被中间人攻击截获

### S6. alembic.ini 硬编码数据库连接字符串

- **文件：** `backend/alembic.ini` 第5行
- **代码：**
  ```ini
  sqlalchemy.url = postgresql://quantmind:quantmind@localhost:5432/quantmind
  ```
- **描述：** 数据库凭据明文硬编码在配置文件中，易被提交到版本控制系统

### S7. .env 文件包含真实凭据且可能被提交到 Git

- **文件：** `.env`、`backend/.env`
- **描述：** 包含数据库密码、API Token 等敏感信息。虽然 `.gitignore` 中排除了 `.env`，但 `prepare_upload_batches.py` 脚本的排除列表表明这些文件存在于磁盘上

### S8. 前端完全缺失认证与授权机制

- **文件：** `frontend/src/api/index.js`、`frontend/src/router/index.js`
- **描述：** 
  - API 请求拦截器无任何 `Authorization` 头
  - 路由无 `beforeEach` 守卫，无 `meta` 权限标记
  - 无登录页面/组件
  - 所有 API 端点（含 AI 渠道管理、通知发送）可被未认证用户直接访问

---

## 二、高级别问题（18项）

### H1. 完全缺失 CORS 中间件配置

- **文件：** `backend/app/main.py`
- **描述：** 未配置 `CORSMiddleware`。可能导致前端无法正常访问 API，或后续为"修复"而添加过于宽松的 `allow_origins=["*"]`

### H2. Swagger/OpenAPI 文档默认暴露

- **文件：** `backend/app/main.py` 第33-36行
- **描述：** `/docs`、`/redoc`、`/openapi.json` 默认暴露完整 API 文档。无认证即可查看所有接口结构，降低攻击成本

### H3. 错误信息泄露内部细节

- **文件：** `backend/app/api/v1/strategy.py` 第58-60行、`backend/app/api/v1/backtest.py` 第48-50行、`backend/app/services/ai/ai_client.py` 第262-264行等多处
- **代码：**
  ```python
  raise HTTPException(status_code=500, detail=f"策略计算失败: {e}")
  ```
- **描述：** 直接将异常 `str(e)` 返回客户端，可能泄露数据库连接串、文件路径、SQL 语句等

### H4. SSRF - 飞书 Webhook URL 未验证

- **文件：** `backend/app/services/notification/feishu_client.py` 第52-59行
- **描述：** `webhook_url` 直接用于 `requests.post()`，无 URL 验证或域名白名单。可被利用向内部网络发起请求

### H5. 数据库会话资源泄露

- **文件：** `backend/app/services/stock_service.py` 第34-35行、`quote_service.py` 第22-23行、`fundamental_service.py` 第34-35行等 8+ 处
- **代码：**
  ```python
  self.db: Session = db or SessionLocal()
  ```
- **描述：** 多个服务类在未传入 `db` 时创建新 `SessionLocal()`，但无机制确保关闭。会导致连接池耗尽

### H6. Redis 客户端初始化存在竞态条件

- **文件：** `backend/app/database/redis.py` 第10-20行
- **描述：** 全局变量 `redis_client` 无锁保护，多线程环境下可能创建多个连接实例

### H7. Flower 监控面板暴露且无认证

- **文件：** `docker-compose.yml` 第159-161行
- **描述：** Celery 任务监控面板暴露所有任务执行情况，未配置 `--basic-auth`

### H8. 所有 Docker 容器以 root 运行

- **文件：** `backend/Dockerfile`、`worker/Dockerfile`、`nginx/Dockerfile`、`frontend/Dockerfile`
- **描述：** 所有 Dockerfile 均未设置 `USER` 指令。容器内进程以 root 身份运行，攻击者获得 RCE 后直接拥有 root 权限

### H9. Nginx 完全缺失安全 HTTP 头

- **文件：** `nginx/default.conf`、`nginx/nginx.conf`
- **描述：** 未设置 `X-Frame-Options`、`X-Content-Type-Options`、`Strict-Transport-Security`、`Content-Security-Policy` 等任何安全头

### H10. Shell 脚本命令注入风险

- **文件：** `scripts/backup.sh` 第17行、`scripts/restore.sh` 第24/26行
- **代码：**
  ```bash
  docker compose exec -T postgres pg_dump -U $POSTGRES_USER $POSTGRES_DB > $BACKUP_FILE
  ```
- **描述：** 变量未加双引号，含空格或特殊字符时可导致命令注入。`restore.sh` 的 `$BACKUP_FILE` 直接来自用户输入 `$1`

### H11. `source .env` 存在任意代码执行风险

- **文件：** `scripts/backup.sh` 第14行、`scripts/restore.sh` 第20行
- **代码：**
  ```bash
  source .env 2>/dev/null || true
  ```
- **描述：** `.env` 文件被篡改时可执行任意 Shell 命令

### H12. Celery Broker/Backend 硬编码且无认证

- **文件：** `worker/app/celery_app.py` 第4-8行
- **代码：**
  ```python
  broker="redis://redis:6379/0",
  backend="redis://redis:6379/0",
  ```
- **描述：** 未从环境变量读取，未使用密码认证，且与 `.env` 配置不一致（broker 应为 DB1，backend 应为 DB2）

### H13. AI API Key 以明文存储在数据库中

- **文件：** `backend/app/models/ai_channel.py` 第15行
- **描述：** `api_key` 字段为明文 String 存储，未加密。通过 SQL 注入或数据库访问即可获取所有 API Key

### H14. 应用默认运行在开发模式

- **文件：** `backend/.env` 第3行、`backend/app/core/config.py` 第8行
- **描述：** `APP_ENV=development` 启用 SQL echo 日志，泄露 SQL 参数。生产部署时若忘记修改将暴露敏感日志

### H15. 前端 ElMessage 未导入导致运行时崩溃

- **文件：** `frontend/src/views/StockPool.vue` 第81行、`StockDetail.vue` 第85/95行、`ChannelManage.vue` 第70行、`NotificationHistory.vue` 第27/34行
- **描述：** 使用了 `ElMessage.success()` 但未 `import { ElMessage } from 'element-plus'`。调用时抛出 `ReferenceError`，用户操作成功后看不到提示

### H16. 前端大量未处理的 Promise Rejection

- **文件：** `ChannelManage.vue`（8处）、`Backtest.vue`（4处）、`NotificationHistory.vue`（3处）、`AIAnalysis.vue`（3处）
- **描述：** 大量异步函数无 try-catch。API 失败时对话框不关闭、loading 状态卡住、用户无错误反馈

### H17. 前端路由配置无任何访问控制

- **文件：** `frontend/src/router/index.js` 第1-52行
- **描述：** 所有 8 个路由均为公开路由，`/channels`（含 API Key）和 `/notifications`（通知发送）等敏感路由未保护

### H18. 后端 API 端口直接暴露，绕过 Nginx

- **文件：** `docker-compose.yml` 第72-73行
- **描述：** 端口 8000 直接暴露到宿主机，攻击者可绕过 Nginx 安全防护直接访问后端

---

## 三、中级别问题（20项）

### M1. SQL LIKE 通配符注入
- **文件：** `backend/app/services/stock_service.py` 第116-119行
- **描述：** `ilike(f"%{keyword}%")` 未转义 `%` 和 `_`，攻击者可传入 `%` 匹配所有记录

### M2. 无速率限制
- **文件：** 全部 API 端点
- **描述：** 未配置 Rate Limiting。可高频调用 AI 接口消耗额度，或批量请求造成 DoS

### M3. 批量接口无数量上限
- **文件：** `backend/app/schemas/strategy.py` 第42-44行、`backend/app/schemas/backtest.py` 第18-24行
- **描述：** `ts_codes: List[str]` 无 `max_length` 限制，可传入数千个代码耗尽资源

### M4. 过度宽泛的异常捕获（60+处）
- **文件：** 全项目
- **描述：** 60+处 `except Exception`，吞没编程错误，隐藏 `KeyboardInterrupt` 等。`ai_client.py:188` 的 `except Exception: pass` 完全静默

### M5. Webhook URL 在 API 响应中明文返回
- **文件：** `backend/app/api/v1/notification.py` 第138-146行
- **描述：** 飞书 Webhook URL（含认证 token）明文返回客户端

### M6. 开发模式 SQL 日志开启
- **文件：** `backend/app/database/session.py` 第7-12行
- **描述：** `echo=settings.APP_ENV == "development"` 会输出所有 SQL 参数到日志

### M7. 源代码通过卷挂载到运行容器
- **文件：** `docker-compose.yml` 第74-76/104-106/134-136行
- **描述：** 生产环境挂载宿主机源码目录到容器，容器可修改宿主机文件

### M8. 未配置容器安全限制
- **文件：** `docker-compose.yml` 全文
- **描述：** 无 `no-new-privileges`、`read_only`、`cap_drop: [ALL]` 等安全加固

### M9. Nginx 无速率限制
- **文件：** `nginx/default.conf`、`nginx/nginx.conf`
- **描述：** 未配置 `limit_req_zone`，API 可被暴力请求

### M10. Nginx 配置冲突
- **文件：** `nginx/nginx.conf` 和 `nginx/default.conf`
- **描述：** 两个文件都监听 80 端口但配置不同，`proxy_pass` 尾部斜杠不一致导致行为差异

### M11. WebSocket 端点未授权访问
- **文件：** `nginx/default.conf` 第21-26行
- **描述：** `/ws/` 端点无认证，任何人可建立 WebSocket 连接

### M12. Celery 未配置任务时间限制
- **文件：** `worker/app/celery_app.py` 第10-16行
- **描述：** 无 `task_time_limit`/`task_soft_time_limit`，卡死任务将永久阻塞 Worker

### M13. Celery 任务结果无过期时间
- **文件：** `worker/app/celery_app.py`
- **描述：** 未配置 `result_expires`，任务结果永久存储导致 Redis 内存增长

### M14. Celery Beat 使用 Django 调度器但项目是 FastAPI
- **文件：** `docker-compose.yml` 第133行
- **描述：** `django_celery_beat.schedulers:DatabaseScheduler` 在 FastAPI 项目中可能导致运行时错误

### M15. 备份文件未加密
- **文件：** `scripts/backup.sh` 第20-25行
- **描述：** 数据库备份仅 gzip 压缩未加密，明文 SQL 含 API Key 等敏感数据

### M16. 前端 API Key 编辑时可能暴露明文
- **文件：** `frontend/src/views/ChannelManage.vue` 第40-47行
- **描述：** `Object.assign(channelForm, row)` 将完整 API Key 复制到前端内存

### M17. 前端缺少 CSRF 防护
- **文件：** `frontend/src/api/index.js` 第4-8行
- **描述：** axios 未配置 `xsrfCookieName`/`xsrfHeaderName`

### M18. 前端 StockTable v-model 直接绑定 props
- **文件：** `frontend/src/components/StockTable.vue` 第100-101行
- **描述：** `v-model:current-page="props.page"` 违反单向数据流，分页功能异常

### M19. 前端多处 .toFixed() 未检查空值
- **文件：** `StockDetail.vue` 第130行、`AIAnalysis.vue` 第176行、`PortfolioDiagnosis.vue` 第58/68行、`StockTable.vue` 第64行
- **描述：** 对可能为 null/undefined 的值调用 `.toFixed()` 导致 `TypeError` 白屏

### M20. 前端 Dashboard Promise.all 任一失败导致整页空白
- **文件：** `frontend/src/api/dashboard.js` 第8-13行
- **描述：** 4个 API 用 `Promise.all`，任一失败导致全部数据不显示。应改用 `Promise.allSettled`

---

## 四、低级别问题（12项）

### L1. Bug - 引用不存在的模型字段 `ann_date`
- **文件：** `backend/app/services/ai/stock_analysis.py` 第38-46行
- **描述：** `Fundamental` 模型无 `ann_date` 字段，应为 `trade_date`。运行时抛出 `AttributeError`

### L2. `datetime.utcnow()` 已弃用
- **文件：** 全项目约10处
- **描述：** Python 3.12+ 已弃用，返回 naive datetime。应使用 `datetime.now(timezone.utc)`

### L3. `_extract_json` 方法脆弱
- **文件：** `backend/app/services/ai/ai_client.py` 第222-232行
- **描述：** 简单字符串查找提取 JSON，无法处理嵌套结构

### L4. 回测引擎盈利交易计算逻辑有误
- **文件：** `backend/app/services/backtest/engine.py` 第102-107行
- **描述：** 假设交易严格 buy-sell 配对，连续买入后卖出时统计不准确

### L5. 回测引擎 `current_prices` 空日历时未初始化
- **文件：** `backend/app/services/backtest/engine.py` 第99行
- **描述：** 日历为空时 `current_prices` 为空字典，`final_capital` 计算为 0

### L6. `__dict__` 序列化泄露 SQLAlchemy 内部状态
- **文件：** `stock_analysis.py` 第36行、`strategy/manager.py` 第74-76行
- **描述：** 包含 `_sa_instance_state` 内部字段

### L7. Nginx 未隐藏版本号
- **文件：** `nginx/nginx.conf`、`nginx/default.conf`
- **描述：** 未设置 `server_tokens off`

### L8. docker-compose.yml 使用已废弃的 version 字段
- **文件：** `docker-compose.yml` 第1行

### L9. 前端 StockDetail 路由参数非响应式
- **文件：** `frontend/src/views/StockDetail.vue` 第18-19行
- **描述：** 未 `watch` 路由参数，同组件不同参数间导航不更新数据

### L10. 前端未使用的 pinia 依赖
- **文件：** `frontend/package.json` 第15行
- **描述：** 声明了 pinia 但无任何 store 使用

### L11. 前端 console.error 泄露错误细节到生产环境
- **文件：** `frontend/src/api/index.js` 第20行等多处

### L12. 根路径暴露环境信息
- **文件：** `backend/app/main.py` 第41-47行
- **描述：** `GET /` 返回 `APP_ENV` 值，攻击者可判断是否为开发环境

---

## 五、修复优先级建议

### 第一优先级（立即修复 - 严重）
1. **S1+S8:** 为所有 API 端点添加认证中间件（JWT/API Key），前端实现登录和路由守卫
2. **S2+S6+S7:** 修改数据库密码为强密码，从 `alembic.ini` 移除硬编码凭据，确保 `.env` 不提交 Git
3. **S3+S4:** 移除 PostgreSQL 和 Redis 的端口暴露，为 Redis 配置密码认证
4. **S5:** 配置 Nginx HTTPS/TLS

### 第二优先级（尽快修复 - 高）
5. **H1+H2:** 配置 CORS 中间件，生产环境禁用 `/docs`、`/redoc`
6. **H3:** 错误响应不返回内部异常详情
7. **H5+H6:** 修复数据库会话泄露和 Redis 竞态条件
8. **H8:** 所有 Dockerfile 添加非特权 `USER`
9. **H9:** Nginx 添加安全 HTTP 头
10. **H10+H11:** Shell 脚本变量加引号，替换 `source .env` 为安全解析方式
11. **H12:** Celery 连接从环境变量读取并配置认证
12. **H13:** API Key 加密存储
13. **H14:** `APP_ENV` 默认改为 `production`
14. **H15+H16:** 前端修复 ElMessage 导入和未处理 Promise

### 第三优先级（计划修复 - 中）
15. 添加速率限制（M2+M9）
16. 批量接口添加数量上限（M3）
17. 收窄异常捕获范围（M4）
18. 添加容器安全限制（M8）
19. Celery 配置时间限制和结果过期（M12+M13）
20. 前端修复 v-model props 绑定、空值检查、Promise.allSettled（M18+M19+M20）

### 第四优先级（逐步改善 - 低）
21. 修复 `ann_date` Bug（L1）
22. 升级 `datetime.utcnow()`（L2）
23. 其他代码质量改进

---

*报告完毕。如需针对任何具体问题展开分析或开始修复，请告知。*
