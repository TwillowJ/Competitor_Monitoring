"""电商竞品监控核心工具集"""

import requests
import sqlite3
import json
import logging
from typing import Dict, List, Optional, Any
from datetime import datetime
from pathlib import Path

logger = logging.getLogger(__name__)


class WebBrowseTool:
    """网页浏览工具 - 获取原始 HTML"""

    def __init__(self, timeout: int = 30):
        self.timeout = timeout
        self.headers = {
            'User-Agent': 'Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36',
            'Accept': 'text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8',
            'Accept-Language': 'zh-CN,zh;q=0.9,en;q=0.8',
            'Accept-Encoding': 'gzip, deflate',
            'Connection': 'keep-alive',
        }

    def get_webpage(self, url: str) -> Dict[str, Any]:
        """
        获取网页 HTML 内容

        Args:
            url: 目标网页 URL

        Returns:
            包含 HTML 内容和元数据的字典
        """
        try:
            logger.info(f"正在访问: {url}")
            response = requests.get(url, headers=self.headers, timeout=self.timeout)
            response.raise_for_status()
            response.encoding = response.apparent_encoding  # 自动检测编码

            html_content = response.text

            return {
                "success": True,
                "url": url,
                "html": html_content,
                "status_code": response.status_code,
                "content_length": len(html_content),
                "timestamp": datetime.now().isoformat()
            }

        except requests.exceptions.RequestException as e:
            logger.error(f"访问网页失败 {url}: {str(e)}")
            return {
                "success": False,
                "url": url,
                "error": str(e),
                "timestamp": datetime.now().isoformat()
            }


class LLMExtractTool:
    """LLM 驱动的信息提取工具 - 核心创新点"""

    def __init__(self, llm):
        """
        Args:
            llm: LangChain LLM 实例（如 ChatOpenAI）
        """
        self.llm = llm

    def extract_key_info(self, html_content: str, schema: Dict[str, str]) -> Dict[str, Any]:
        """
        使用 LLM 从 HTML 中提取结构化信息

        这是核心创新：使用 LLM 理解 HTML 结构，而非脆弱的 CSS Selector
        极大提升了对竞品页面改版的鲁棒性

        Args:
            html_content: HTML 页面内容
            schema: 提取字段定义，例如 {"price": "float", "stock_status": "string"}

        Returns:
            提取的结构化数据
        """
        try:
            # 限制 HTML 长度，避免超出 token 限制
            html_snippet = html_content[:15000] if len(html_content) > 15000 else html_content

            # 构建提取 Prompt
            schema_description = "\n".join([f"- {key}: {value}" for key, value in schema.items()])

            prompt = f"""你是一个专业的电商数据提取专家。请从以下电商商品页面的 HTML 中提取关键信息。

要提取的字段:
{schema_description}

HTML 内容（片段）:
```html
{html_snippet}
```

请严格按照以下 JSON 格式输出，不要添加任何其他文字:
{{
  "price": 价格数值（float，如果未找到则为 null）,
  "stock_status": 库存状态（string，如"有货"、"缺货"、"预售"等，未找到则为 "未知"）,
  "promo_text": 促销文案（string，提取所有促销相关文字，如"满300减30"、"买赠活动"等，未找到则为 ""）,
  "sales_volume": 销量（int，已售出件数，未找到则为 null）,
  "review_count": 评论数（int，未找到则为 null）,
  "rating": 评分（float，如 4.8，未找到则为 null）
}}

注意:
1. 只输出 JSON，不要有任何解释文字
2. 数值类型必须是数字，不是字符串
3. 如果某个字段在页面中找不到，使用 null 或空字符串
4. 促销文案要尽可能完整地提取
"""

            # 调用 LLM
            logger.info("正在调用 LLM 提取页面信息...")
            response = self.llm.invoke(prompt)

            # 解析 LLM 返回的 JSON
            content = response.content if hasattr(response, 'content') else str(response)

            # 清理可能的 markdown 代码块标记
            content = content.strip()
            if content.startswith("```json"):
                content = content[7:]
            if content.startswith("```"):
                content = content[3:]
            if content.endswith("```"):
                content = content[:-3]
            content = content.strip()

            extracted_data = json.loads(content)

            logger.info(f"LLM 提取成功: {extracted_data}")

            return {
                "success": True,
                "data": extracted_data,
                "timestamp": datetime.now().isoformat()
            }

        except json.JSONDecodeError as e:
            logger.error(f"LLM 返回的不是有效 JSON: {e}")
            logger.error(f"LLM 返回内容: {content}")
            return {
                "success": False,
                "error": f"JSON 解析失败: {str(e)}",
                "raw_response": content
            }
        except Exception as e:
            logger.error(f"信息提取失败: {str(e)}")
            return {
                "success": False,
                "error": str(e)
            }


class StateDatabaseTool:
    """状态数据库工具 - 使用 SQLite 存储历史监控数据"""

    def __init__(self, db_path: str):
        self.db_path = db_path
        self._init_database()

    def _init_database(self):
        """初始化数据库表"""
        Path(self.db_path).parent.mkdir(parents=True, exist_ok=True)

        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()

        # 创建监控历史表
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS monitoring_history (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                product_id TEXT NOT NULL,
                competitor_name TEXT NOT NULL,
                competitor_url TEXT NOT NULL,
                price REAL,
                stock_status TEXT,
                promo_text TEXT,
                sales_volume INTEGER,
                review_count INTEGER,
                rating REAL,
                raw_data TEXT,
                timestamp TEXT NOT NULL,
                created_at DATETIME DEFAULT CURRENT_TIMESTAMP
            )
        ''')

        # 创建索引
        cursor.execute('''
            CREATE INDEX IF NOT EXISTS idx_product_competitor
            ON monitoring_history(product_id, competitor_name, timestamp DESC)
        ''')

        conn.commit()
        conn.close()
        logger.info(f"数据库初始化完成: {self.db_path}")

    def read_history(self, product_id: str, competitor_name: str) -> Optional[Dict]:
        """
        读取最近一次的监控历史

        Args:
            product_id: 产品 ID
            competitor_name: 竞品名称

        Returns:
            最近的监控数据，如果不存在则返回 None
        """
        try:
            conn = sqlite3.connect(self.db_path)
            cursor = conn.cursor()

            cursor.execute('''
                SELECT price, stock_status, promo_text, sales_volume, review_count, rating, timestamp
                FROM monitoring_history
                WHERE product_id = ? AND competitor_name = ?
                ORDER BY timestamp DESC
                LIMIT 1
            ''', (product_id, competitor_name))

            row = cursor.fetchone()
            conn.close()

            if row:
                return {
                    "price": row[0],
                    "stock_status": row[1],
                    "promo_text": row[2],
                    "sales_volume": row[3],
                    "review_count": row[4],
                    "rating": row[5],
                    "timestamp": row[6]
                }
            else:
                return None

        except Exception as e:
            logger.error(f"读取历史数据失败: {str(e)}")
            return None

    def write_history(self, product_id: str, competitor_name: str, competitor_url: str, data: Dict) -> bool:
        """
        写入监控数据

        Args:
            product_id: 产品 ID
            competitor_name: 竞品名称
            competitor_url: 竞品 URL
            data: 监控数据

        Returns:
            是否写入成功
        """
        try:
            conn = sqlite3.connect(self.db_path)
            cursor = conn.cursor()

            cursor.execute('''
                INSERT INTO monitoring_history
                (product_id, competitor_name, competitor_url, price, stock_status, promo_text,
                 sales_volume, review_count, rating, raw_data, timestamp)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            ''', (
                product_id,
                competitor_name,
                competitor_url,
                data.get("price"),
                data.get("stock_status"),
                data.get("promo_text"),
                data.get("sales_volume"),
                data.get("review_count"),
                data.get("rating"),
                json.dumps(data, ensure_ascii=False),
                datetime.now().isoformat()
            ))

            conn.commit()
            conn.close()

            logger.info(f"历史数据已保存: {product_id} - {competitor_name}")
            return True

        except Exception as e:
            logger.error(f"写入历史数据失败: {str(e)}")
            return False


class AlertTool:
    """预警工具 - 发送监控预警"""

    def __init__(self, config: Dict):
        self.config = config

    def send_alert(self, message: str, level: str = "Medium") -> bool:
        """
        发送预警

        Args:
            message: 预警消息
            level: 预警级别（High/Medium/Low）

        Returns:
            是否发送成功
        """
        try:
            channels = self.config.get("notifications", {}).get("channels", [])

            # MVP 阶段：只实现终端输出
            if "terminal" in channels:
                self._send_terminal_alert(message, level)
                return True

            # TODO: 实现飞书、钉钉 webhook
            if "feishu" in channels and self.config.get("notifications", {}).get("feishu", {}).get("enabled"):
                # self._send_feishu_alert(message, level)
                pass

            if "dingtalk" in channels and self.config.get("notifications", {}).get("dingtalk", {}).get("enabled"):
                # self._send_dingtalk_alert(message, level)
                pass

            return True

        except Exception as e:
            logger.error(f"发送预警失败: {str(e)}")
            return False

    def _send_terminal_alert(self, message: str, level: str):
        """终端输出预警"""
        level_symbols = {
            "High": "🔴",
            "Medium": "🟡",
            "Low": "🟢"
        }
        symbol = level_symbols.get(level, "⚪")

        print(f"\n{'='*60}")
        print(f"{symbol} 【{level} 级预警】")
        print(f"{'='*60}")
        print(message)
        print(f"{'='*60}\n")

        logger.info(f"预警已发送 [{level}]: {message[:100]}...")


# 工具实例化函数
def get_tools(config: Dict, llm) -> Dict:
    """
    获取所有工具实例

    Args:
        config: 配置字典
        llm: LangChain LLM 实例

    Returns:
        工具字典
    """
    db_path = config.get("storage", {}).get("path", "data/competitor_monitor.db")

    return {
        "web_browser": WebBrowseTool(),
        "llm_extractor": LLMExtractTool(llm),
        "state_db": StateDatabaseTool(db_path),
        "alerter": AlertTool(config)
    }
