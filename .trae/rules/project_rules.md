
# QuantMind 项目开发规范

## 核心原则

1. **禁止屎山代码**
   - 单个代码文件不超过 500 行
   - 禁止创建万能文件
   - 采用模块化设计
   - 所有功能低耦合

2. **接口抽象**
   - 所有外部服务必须接口抽象
   - 所有配置必须通过环境变量

3. **代码质量**
   - 每个模块有 README
   - 有异常处理
   - 有日志
   - 有测试
   - 有类型注释

## 目录规范

### 后端

```
backend/app/
├── api/              # 接口层
├── core/             # 核心配置
├── database/         # 数据库
├── models/           # ORM模型
├── schemas/          # 数据结构
├── market/           # 行情数据
├── strategy/         # 策略系统
│   ├── technical/    # 技术分析
│   ├── fundamental/  # 基本面分析
│   ├── capital/      # 资金分析
│   ├── sentiment/    # 情绪分析
│   ├── theme/        # 题材分析
│   └── ai_score/     # AI评分
├── ai/               # AI系统
├── notification/     # 通知系统
├── scheduler/        # 任务调度
├── utils/            # 工具
└── tests/            # 测试
```

## AI系统规范

支持 OpenAI Compatible API，可切换多种模型：

- OpenAI
- DeepSeek
- 通义千问
- 豆包
- 智谱
- Kimi
- MiniMax

环境变量配置：
```
AI_PROVIDER=
AI_BASE_URL=
AI_API_KEY=
AI_MODEL=
```

## 数据系统规范

- 所有数据源插件化
- 第一阶段支持 Tushare 免费版
- 策略不直接调用数据接口，必须经过数据层

## 数据库表

- stocks: 股票基础信息
- quotes: 行情
- watchlist: 自选股
- strategies: 策略结果
- ai_reports: AI报告
- trade_records: 模拟交易记录
- system_config: 系统配置

## Docker资源限制

- backend: CPU 2核, RAM 1G
- worker: CPU 2核, RAM 2G
- postgres: RAM 1G
- redis: 512M

