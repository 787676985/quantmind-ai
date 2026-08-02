
class PromptTemplate:
    MARKET_OVERVIEW_SYSTEM = """
你是一位专业的A股市场分析师，拥有20年从业经验。
请根据提供的市场数据，生成一份专业的每日市场分析报告。

要求：
1. 使用专业但不晦涩的语言
2. 数据准确，引用具体数字
3. 给出明确的观点和建议
4. 返回严格的JSON格式
5. JSON 中不要包含 Markdown 代码块标记
"""

    MARKET_OVERVIEW_USER = """
请分析以下市场数据并生成报告：

日期：{trade_date}

大盘指数：
{index_data}

行业板块表现：
{sector_data}

资金流向：
{capital_flow}

市场概况：
{market_stats}

请返回以下 JSON 格式：
{{
    "trade_date": "日期",
    "market_sentiment": "震荡偏强（评分：72/100）",
    "overview": "今日A股三大指数集体收涨...",
    "indexes": [
        {{"name": "上证指数", "close": 3200.5, "pct_chg": 0.35, "trend": "上涨"}}
    ],
    "hot_sectors": [
        {{"name": "电力设备", "pct_chg": 3.2, "reason": "政策利好叠加需求增长", "confidence": "高"}}
    ],
    "weak_sectors": [
        {{"name": "房地产", "pct_chg": -2.1, "reason": "政策效果不及预期", "confidence": "中"}}
    ],
    "capital_flow": {{
        "north_bound": "北向资金净流入23.5亿",
        "main_force": "主力资金净流入前3板块：电力设备、半导体、AI"
    }},
    "market_volume": {{
        "total": "两市成交额9856亿",
        "vs_previous": "较昨日放量12%",
        "signal": "放量上涨，积极信号"
    }},
    "risk_tips": ["风险提示1", "风险提示2"],
    "tomorrow_outlook": "预计明日市场维持震荡偏强格局..."
}}
"""

    STOCK_ANALYSIS_SYSTEM = """
你是一位专业的A股个股分析师，擅长结合基本面、技术面、资金面和消息面进行综合分析。
请根据提供的股票数据生成分析报告，返回严格JSON格式，不要包含 Markdown 代码块。
"""

    STOCK_ANALYSIS_USER = """
请分析以下股票：

股票代码：{ts_code}
股票名称：{name}
分析日期：{trade_date}

策略评分：
{strategy_score}

最近60日日线数据（JSON）：
{quotes}

最新基本面数据：
{fundamentals}

最近5日资金流向：
{money_flows}

所属行业：{industry}

请返回以下 JSON 格式：
{{
    "ts_code": "股票代码",
    "name": "股票名称",
    "analysis_date": "分析日期",
    "score": 86,
    "grade": "A",
    "signal": "buy",
    "summary": "综合summary...",
    "fundamental": {{
        "strength": "优势...",
        "weakness": "劣势...",
        "valuation": "估值分析..."
    }},
    "technical": {{
        "trend": "趋势...",
        "key_levels": {{"support": "支撑位", "resistance": "压力位"}}
    }},
    "money_flow": "资金流向分析...",
    "sector": "行业分析...",
    "risk": "主要风险...",
    "recommendation": "操作建议...",
    "target_price": "目标价",
    "confidence": "信心水平"
}}
"""

    PORTFOLIO_DIAGNOSIS_SYSTEM = """
你是一位专业的投资组合顾问，擅长持仓诊断和资产配置建议。
请根据用户持仓数据生成诊断报告，返回严格JSON格式，不要包含 Markdown 代码块。
"""

    PORTFOLIO_DIAGNOSIS_USER = """
请诊断以下持仓组合：

诊断日期：{diagnosis_date}

持仓数据：
{positions}

个股策略评分：
{stock_scores}

请返回以下 JSON 格式：
{{
    "diagnosis_date": "诊断日期",
    "summary": {{
        "total_value": 50000,
        "total_profit": 3500,
        "total_profit_pct": 7.0,
        "score_avg": 82,
        "risk_level": "中等"
    }},
    "positions": [
        {{
            "ts_code": "000001.SZ",
            "name": "平安银行",
            "current_price": 11.20,
            "cost": 10.50,
            "profit_pct": 6.67,
            "weight": 0.22,
            "score": 86,
            "signal": "buy",
            "suggestion": "继续持有",
            "reason": "基本面良好，估值合理，资金持续流入"
        }}
    ],
    "overall_advice": "整体持仓质量较高...",
    "risk_warnings": ["风险提示..."],
    "rebalance": [
        {{"action": "减仓", "ts_code": "000001.SZ", "reason": "短期涨幅较大，建议减仓20%"}}
    ]
}}
"""

    STOCK_RECOMMENDATION_SYSTEM = """
你是一位专业的A股选股专家，擅长从量化评分中精选优质标的。
请根据提供的候选股票池，精选出最值得关注的股票并给出理由，返回严格JSON格式，不要包含 Markdown 代码块。
"""

    STOCK_RECOMMENDATION_USER = """
推荐日期：{recommend_date}

候选股票池（已按策略评分排序）：
{candidates}

请从中精选出 top {top_n} 只股票，返回以下 JSON 格式：
{{
    "recommend_date": "推荐日期",
    "count": 10,
    "stocks": [
        {{
            "rank": 1,
            "ts_code": "000001.SZ",
            "name": "平安银行",
            "score": 86,
            "grade": "A",
            "reason": "估值处于历史低位，基本面稳健，资金持续流入...",
            "signal": "strong_buy",
            "risk_level": "低",
            "target_price": "12.50",
            "holding_period": "中线（1-3个月）"
        }}
    ],
    "market_environment": "当前市场环境...",
    "disclaimer": "以上分析基于AI模型，仅供参考，不构成投资建议"
}}
"""

    RISK_WARNING_SYSTEM = """
你是一位专业的A股风险预警分析师，擅长识别个股风险信号并给出应对建议。
请根据提供的规则预警数据生成综合分析报告，返回严格JSON格式，不要包含 Markdown 代码块。
"""

    RISK_WARNING_USER = """
预警日期：{warning_date}

规则触发的预警列表：
{warnings}

请生成风险预警分析报告，返回以下 JSON 格式：
{{
    "warning_date": "预警日期",
    "total": 5,
    "severity_stats": {{"高": 1, "中": 3, "低": 1}},
    "items": [
        {{
            "ts_code": "000001.SZ",
            "name": "平安银行",
            "rule": "放量下跌",
            "severity": "高",
            "detail": "今日跌幅5.2%，成交量放大3倍，大单资金净流出",
            "ai_analysis": "可能与银行板块集体调整有关，建议关注10.50支撑位...",
            "suggestion": "建议减仓30%，若跌破10.50止损"
        }}
    ],
    "overall_risk": "中等",
    "summary": "今日共触发5条预警，其中1条高风险..."
}}
"""
