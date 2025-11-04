"""LangGraph 电商竞品监控工作流

核心工作流：配置加载 → 循环监控 → 浏览抓取 → LLM提取 → 读历史 → 分析决策 → 预警判断 → 写入历史
"""

from typing import TypedDict, List, Dict, Any
from langgraph.graph import StateGraph, END
from langchain_openai import ChatOpenAI
import logging

from ..tools.tools import get_tools

logger = logging.getLogger(__name__)


# 定义 Agent 状态
class MonitoringState(TypedDict):
    """监控状态 - Agent 的记忆"""
    product_id: str
    my_sku: str
    my_price: float
    cost_baseline: float
    competitor_name: str
    competitor_url: str
    alert_rules: Dict

    # 工作流中间数据
    html_content: str
    current_data: Dict  # 本次抓取的数据
    history_data: Dict  # 上次的历史数据
    analysis_result: Dict  # LLM 分析结果
    should_alert: bool
    error: str


class CompetitorMonitoringGraph:
    """竞品监控 Agent - LangGraph 实现"""

    def __init__(self, config: Dict):
        self.config = config

        # 初始化 LLM
        llm_config = config.get("llm", {})
        self.llm = ChatOpenAI(
            model=llm_config.get("model", "gpt-4o"),
            temperature=llm_config.get("temperature", 0.3),
            max_tokens=llm_config.get("max_tokens", 3000)
        )

        # 初始化工具
        self.tools = get_tools(config, self.llm)

        # 获取数据提取 schema
        self.data_schema = config.get("monitoring", {}).get("data_schema", {})

        # 构建工作流图
        self.graph = self._build_graph()

    def _build_graph(self) -> StateGraph:
        """构建 LangGraph 工作流"""
        workflow = StateGraph(MonitoringState)

        # 添加节点（按照您规划中的工作流顺序）
        workflow.add_node("browse_webpage", self.browse_webpage)
        workflow.add_node("extract_info", self.extract_info)
        workflow.add_node("read_history", self.read_history)
        workflow.add_node("analyze_changes", self.analyze_changes)
        workflow.add_node("decide_alert", self.decide_alert)
        workflow.add_node("send_alert", self.send_alert)
        workflow.add_node("write_history", self.write_history)

        # 设置入口点
        workflow.set_entry_point("browse_webpage")

        # 定义边（工作流路径）
        workflow.add_edge("browse_webpage", "extract_info")
        workflow.add_edge("extract_info", "read_history")
        workflow.add_edge("read_history", "analyze_changes")
        workflow.add_edge("analyze_changes", "decide_alert")

        # 条件边：是否需要预警
        workflow.add_conditional_edges(
            "decide_alert",
            self.should_send_alert,
            {
                "send": "send_alert",
                "skip": "write_history"
            }
        )

        workflow.add_edge("send_alert", "write_history")
        workflow.add_edge("write_history", END)

        return workflow.compile()

    def browse_webpage(self, state: MonitoringState) -> MonitoringState:
        """节点1: 调用工具 - 浏览网页"""
        logger.info(f"[browse_webpage] 开始访问: {state['competitor_url']}")

        result = self.tools["web_browser"].get_webpage(state["competitor_url"])

        if result.get("success"):
            state["html_content"] = result["html"]
            logger.info(f"[browse_webpage] 成功获取页面，长度: {result['content_length']}")
        else:
            state["error"] = f"访问失败: {result.get('error')}"
            logger.error(f"[browse_webpage] {state['error']}")

        return state

    def extract_info(self, state: MonitoringState) -> MonitoringState:
        """节点2: 调用工具 - 使用 LLM 提取关键信息（核心创新点）"""
        logger.info("[extract_info] 开始调用 LLM 提取页面信息...")

        if state.get("error"):
            return state

        result = self.tools["llm_extractor"].extract_key_info(
            state["html_content"],
            self.data_schema
        )

        if result.get("success"):
            state["current_data"] = result["data"]
            logger.info(f"[extract_info] LLM 提取成功: {result['data']}")
        else:
            state["error"] = f"信息提取失败: {result.get('error')}"
            logger.error(f"[extract_info] {state['error']}")

        return state

    def read_history(self, state: MonitoringState) -> MonitoringState:
        """节点3: 调用工具 - 读取历史数据"""
        logger.info("[read_history] 读取历史监控数据...")

        if state.get("error"):
            return state

        history = self.tools["state_db"].read_history(
            state["product_id"],
            state["competitor_name"]
        )

        if history:
            state["history_data"] = history
            logger.info(f"[read_history] 找到历史数据: {history}")
        else:
            state["history_data"] = {}
            logger.info("[read_history] 首次监控，无历史数据")

        return state

    def analyze_changes(self, state: MonitoringState) -> MonitoringState:
        """节点4: LLM 决策 - 分析变化并生成业务洞察（核心价值）"""
        logger.info("[analyze_changes] LLM 分析变化并生成业务建议...")

        if state.get("error"):
            return state

        # 构建电商运营专家 Prompt
        prompt = self._build_analysis_prompt(state)

        # 调用 LLM 进行业务分析
        response = self.llm.invoke(prompt)
        content = response.content if hasattr(response, 'content') else str(response)

        # 解析 LLM 返回的分析结果
        try:
            # 清理 markdown
            content = content.strip()
            if content.startswith("```json"):
                content = content[7:]
            if content.startswith("```"):
                content = content[3:]
            if content.endswith("```"):
                content = content[:-3]
            content = content.strip()

            import json
            analysis = json.loads(content)
            state["analysis_result"] = analysis

            logger.info(f"[analyze_changes] 分析完成 - 紧急度: {analysis.get('urgency')}")

        except Exception as e:
            logger.error(f"[analyze_changes] 解析 LLM 输出失败: {e}")
            state["analysis_result"] = {
                "change_detected": False,
                "urgency": "Low",
                "insight": "分析失败",
                "suggestion": "请检查日志"
            }

        return state

    def decide_alert(self, state: MonitoringState) -> MonitoringState:
        """节点5: 决策 - 是否需要预警"""
        logger.info("[decide_alert] 判断是否需要发送预警...")

        analysis = state.get("analysis_result", {})
        urgency = analysis.get("urgency", "Low")

        # 预警规则：High 或 Medium 级别触发预警
        state["should_alert"] = urgency in ["High", "Medium"]

        logger.info(f"[decide_alert] 预警判断: {state['should_alert']} (紧急度: {urgency})")

        return state

    def should_send_alert(self, state: MonitoringState) -> str:
        """条件函数: 路由到预警或跳过"""
        return "send" if state.get("should_alert", False) else "skip"

    def send_alert(self, state: MonitoringState) -> MonitoringState:
        """节点6: 调用工具 - 发送预警"""
        logger.info("[send_alert] 发送预警...")

        message = self._build_alert_message(state)
        urgency = state["analysis_result"].get("urgency", "Medium")

        self.tools["alerter"].send_alert(message, urgency)

        return state

    def write_history(self, state: MonitoringState) -> MonitoringState:
        """节点7: 调用工具 - 写入历史记录"""
        logger.info("[write_history] 保存监控数据到数据库...")

        if state.get("error"):
            logger.warning("[write_history] 存在错误，跳过保存")
            return state

        self.tools["state_db"].write_history(
            state["product_id"],
            state["competitor_name"],
            state["competitor_url"],
            state["current_data"]
        )

        return state

    def _build_analysis_prompt(self, state: MonitoringState) -> str:
        """构建电商运营专家分析 Prompt"""
        current = state["current_data"]
        history = state.get("history_data", {})

        history_str = "首次监控，无历史数据" if not history else f'''
历史数据:
- 价格: {history.get("price")} 元
- 库存: {history.get("stock_status")}
- 促销: {history.get("promo_text", "无")}
- 销量: {history.get("sales_volume", "未知")}
- 评论数: {history.get("review_count", "未知")}
- 评分: {history.get("rating", "未知")}
'''

        prompt = f'''你是一个专业的电商运营专家。请分析以下竞品监控数据，并提供业务洞察和运营建议。

监控目标:
- 我方产品: {state["my_sku"]}
- 我方售价: {state["my_price"]} 元
- 成本底线: {state["cost_baseline"]} 元
- 竞品名称: {state["competitor_name"]}

{history_str}

当前数据:
- 价格: {current.get("price")} 元
- 库存: {current.get("stock_status")}
- 促销: {current.get("promo_text", "无")}
- 销量: {current.get("sales_volume", "未知")}
- 评论数: {current.get("review_count", "未知")}
- 评分: {current.get("rating", "未知")}

预警阈值:
- 价格变动阈值: {state["alert_rules"].get("price_change_threshold", 0.05) * 100}%
- 库存预警线: {state["alert_rules"].get("stock_low_threshold", 100)} 件

请分析此变化，并严格按照以下 JSON 格式输出（不要有任何额外文字）:
{{
  "change_detected": true 或 false,
  "change_type": "价格变动" 或 "库存变化" 或 "促销活动" 或 "无变化" 或 "首次监控",
  "urgency": "High" 或 "Medium" 或 "Low",
  "insight": "简洁的业务洞察（1-2句话，例如：竞品A降价9.2%，但仍高于我方底线95元）",
  "suggestion": "可行动的运营建议（具体建议，例如：竞品A启动了'满300减30'活动，可能在为'双11'预热。建议我方启动'买赠'活动对冲，暂不跟进降价。）"
}}

判断逻辑:
1. 如果是首次监控，urgency 设为 "Low"
2. 如果价格下降超过阈值，urgency 设为 "High"
3. 如果发现新的促销活动，urgency 设为 "Medium"
4. 如果库存显著变化，urgency 设为 "Medium"
5. 如果无明显变化，urgency 设为 "Low"

注意:
1. insight 要简洁专业，关注业务影响
2. suggestion 要具体可行，不要空泛建议
3. 要考虑我方成本底线，不要盲目建议降价
'''
        return prompt

    def _build_alert_message(self, state: MonitoringState) -> str:
        """构建预警消息"""
        analysis = state["analysis_result"]
        current = state["current_data"]

        message = f'''
【竞品监控预警】

我方产品: {state["my_sku"]} (¥{state["my_price"]})
竞品: {state["competitor_name"]}

变化类型: {analysis.get("change_type", "未知")}

当前数据:
- 价格: ¥{current.get("price", "未知")}
- 库存: {current.get("stock_status", "未知")}
- 促销: {current.get("promo_text", "无")}

业务洞察:
{analysis.get("insight", "无")}

运营建议:
{analysis.get("suggestion", "无")}

---
监控时间: {current.get("timestamp", "未知")}
竞品链接: {state["competitor_url"]}
'''
        return message

    def run(self, product_config: Dict, competitor: Dict) -> Dict:
        """
        运行单次监控

        Args:
            product_config: 产品配置
            competitor: 竞品配置

        Returns:
            监控结果
        """
        initial_state = MonitoringState(
            product_id=product_config["product_id"],
            my_sku=product_config["my_sku"],
            my_price=product_config["my_price"],
            cost_baseline=product_config["cost_baseline"],
            competitor_name=competitor["name"],
            competitor_url=competitor["url"],
            alert_rules=product_config.get("alert_rules", {}),
            html_content="",
            current_data={},
            history_data={},
            analysis_result={},
            should_alert=False,
            error=""
        )

        try:
            logger.info(f"开始监控: {competitor['name']} ({product_config['my_sku']})")
            final_state = self.graph.invoke(initial_state)

            return {
                "success": not final_state.get("error"),
                "product_id": product_config["product_id"],
                "competitor_name": competitor["name"],
                "current_data": final_state.get("current_data"),
                "analysis": final_state.get("analysis_result"),
                "alert_sent": final_state.get("should_alert", False),
                "error": final_state.get("error", "")
            }

        except Exception as e:
            logger.error(f"监控流程异常: {str(e)}", exc_info=True)
            return {
                "success": False,
                "product_id": product_config["product_id"],
                "competitor_name": competitor["name"],
                "error": str(e)
            }
