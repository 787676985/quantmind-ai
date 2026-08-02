
from typing import Any, Dict, List


class MessageTemplates:
    MAX_LENGTH = 4000

    @staticmethod
    def _truncate(text: str, max_length: int = MAX_LENGTH) -> str:
        if len(text) <= max_length:
            return text
        return text[:max_length - 3] + "..."

    @staticmethod
    def _indexes_lines(indexes: List[Dict[str, Any]]) -> str:
        lines = []
        for item in indexes:
            name = item.get("name", "")
            close = item.get("close", 0)
            pct = item.get("pct_chg", 0)
            lines.append(f"- {name}：{close}（{pct:+.2f}%）")
        return "\n".join(lines) if lines else "- 暂无数据"

    @staticmethod
    def _sectors_lines(sectors: List[Dict[str, Any]]) -> str:
        lines = []
        for item in sectors:
            name = item.get("name", "")
            pct = item.get("pct_chg", 0)
            reason = item.get("reason", "")
            lines.append(f"- {name}：{pct:+.2f}%（{reason}）")
        return "\n".join(lines) if lines else "- 暂无数据"

    @staticmethod
    def market_overview(data: Dict[str, Any]) -> Dict[str, Any]:
        date = data.get("trade_date", "")
        indexes = data.get("indexes", [])
        hot_sectors = data.get("hot_sectors", [])
        weak_sectors = data.get("weak_sectors", [])
        capital_flow = data.get("capital_flow", {})
        market_volume = data.get("market_volume", {})
        risk_tips = data.get("risk_tips", [])
        tomorrow_outlook = data.get("tomorrow_outlook", "")
        sentiment = data.get("market_sentiment", "")

        risk_lines = "\n".join(f"- {tip}" for tip in risk_tips) if risk_tips else "- 暂无"

        content = f"""{sentiment}

**📈 指数表现：**
{MessageTemplates._indexes_lines(indexes)}

**🔥 热点板块：**
{MessageTemplates._sectors_lines(hot_sectors)}

**❄️ 弱势板块：**
{MessageTemplates._sectors_lines(weak_sectors)}

**💰 资金流向：**
- 北向资金：{capital_flow.get("north_bound", "暂无")}
- 主力资金：{capital_flow.get("main_force", "暂无")}

**📊 市场量能：**
- 成交额：{market_volume.get("total", "暂无")}
- 环比：{market_volume.get("vs_previous", "暂无")}
- 信号：{market_volume.get("signal", "暂无")}

**⚠️ 风险提示：**
{risk_lines}

**🔮 明日展望：**
{tomorrow_outlook}"""

        return {
            "title": f"📊 每日市场总览 - {date}",
            "content": MessageTemplates._truncate(content),
            "template": "blue",
        }

    @staticmethod
    def stock_recommendation(data: Dict[str, Any]) -> Dict[str, Any]:
        date = data.get("recommend_date", "")
        stocks = data.get("stocks", [])
        market_env = data.get("market_environment", "")
        disclaimer = data.get("disclaimer", "以上分析基于AI模型，仅供参考，不构成投资建议")

        lines = []
        for stock in stocks:
            rank = stock.get("rank", 0)
            name = stock.get("name", "")
            ts_code = stock.get("ts_code", "")
            score = stock.get("score", 0)
            grade = stock.get("grade", "")
            signal = stock.get("signal", "")
            reason = stock.get("reason", "")
            risk_level = stock.get("risk_level", "")
            lines.append(
                f"{rank}. {name}（{ts_code}）\n"
                f"   评分：{score} | 评级：{grade} | 信号：{signal}\n"
                f"   推荐理由：{reason}\n"
                f"   风险等级：{risk_level}"
            )

        content = f"""{market_env}

**推荐列表（前{len(stocks)}）：**
{"\n\n".join(lines) if lines else "- 暂无推荐"}

**⚠️ {disclaimer}**"""

        return {
            "title": f"⭐ 今日选股推荐 - {date}",
            "content": MessageTemplates._truncate(content),
            "template": "green",
        }

    @staticmethod
    def risk_warning(data: Dict[str, Any]) -> Dict[str, Any]:
        date = data.get("warning_date", "")
        total = data.get("total", 0)
        items = data.get("items", [])
        overall_risk = data.get("overall_risk", "低")

        high_risks = [i for i in items if i.get("severity") == "高"]
        medium_risks = [i for i in items if i.get("severity") == "中"]
        low_risks = [i for i in items if i.get("severity") == "低"]

        def _render_risk_group(group: List[Dict[str, Any]]) -> str:
            if not group:
                return "- 暂无"
            lines = []
            for item in group:
                lines.append(
                    f"- {item.get('name', '')}（{item.get('ts_code', '')}）：{item.get('rule', '')}\n"
                    f"  {item.get('detail', '')}\n"
                    f"  AI分析：{item.get('ai_analysis', '')}\n"
                    f"  建议：{item.get('suggestion', '')}"
                )
            return "\n".join(lines)

        content = f"""今日共触发 {total} 条预警

**🔴 高风险：**
{_render_risk_group(high_risks)}

**🟠 中风险：**
{_render_risk_group(medium_risks)}

**🟡 低风险：**
{_render_risk_group(low_risks)}

**整体风险等级：{overall_risk}**"""

        return {
            "title": f"🚨 风险预警 - {date}",
            "content": MessageTemplates._truncate(content),
            "template": "red",
        }

    @staticmethod
    def daily_summary(
        date: str,
        market_summary: str,
        top_gainers: List[Dict[str, Any]],
        top_losers: List[Dict[str, Any]],
        tomorrow_focus: str,
        signal_changes: str,
    ) -> Dict[str, Any]:
        gainers = "\n".join(
            f"- {s.get('name', '')}（{s.get('ts_code', '')}）：{s.get('pct_chg', 0):+.2f}%"
            for s in top_gainers
        ) if top_gainers else "- 暂无"
        losers = "\n".join(
            f"- {s.get('name', '')}（{s.get('ts_code', '')}）：{s.get('pct_chg', 0):+.2f}%"
            for s in top_losers
        ) if top_losers else "- 暂无"

        content = f"""**📈 今日市场：**
{market_summary}

**🏆 今日涨幅前5：**
{gainers}

**📉 今日跌幅前5：**
{losers}

**💡 明日关注：**
{tomorrow_focus}

**📊 策略信号变化：**
{signal_changes}"""

        return {
            "title": f"📝 收盘复盘 - {date}",
            "content": MessageTemplates._truncate(content),
            "template": "blue",
        }

    @staticmethod
    def strategy_report(
        date: str,
        total_stocks: int,
        grade_counts: Dict[str, int],
        top_10: List[Dict[str, Any]],
        bottom_5: List[Dict[str, Any]],
        risers: List[Dict[str, Any]],
        fallers: List[Dict[str, Any]],
    ) -> Dict[str, Any]:
        content = f"""**今日评分概况：**
- 评分股票总数：{total_stocks}
- S级（≥90）：{grade_counts.get('S', 0)}
- A级（80-89）：{grade_counts.get('A', 0)}
- B级（70-79）：{grade_counts.get('B', 0)}
- C级（60-69）：{grade_counts.get('C', 0)}
- D级（<60）：{grade_counts.get('D', 0)}

**🏆 评分 Top 10：**
{"\n".join(f"{i+1}. {s.get('name', '')}（{s.get('ts_code', '')}）：{s.get('total_score', 0)}" for i, s in enumerate(top_10)) if top_10 else '- 暂无'}

**📉 评分 Bottom 5：**
{"\n".join(f"{i+1}. {s.get('name', '')}（{s.get('ts_code', '')}）：{s.get('total_score', 0)}" for i, s in enumerate(bottom_5)) if bottom_5 else '- 暂无'}

**📈 评分上升最快：**
{"\n".join(f"- {s.get('name', '')}（{s.get('ts_code', '')}）：{s.get('score_change', 0):+.2f}" for s in risers) if risers else '- 暂无'}

**📉 评分下降最快：**
{"\n".join(f"- {s.get('name', '')}（{s.get('ts_code', '')}）：{s.get('score_change', 0):+.2f}" for s in fallers) if fallers else '- 暂无'}"""

        return {
            "title": f"📊 策略评分日报 - {date}",
            "content": MessageTemplates._truncate(content),
            "template": "blue",
        }

    @staticmethod
    def manual(title: str, content: str) -> Dict[str, Any]:
        return {
            "title": title,
            "content": MessageTemplates._truncate(content),
            "template": "blue",
        }
