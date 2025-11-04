"""e-Ops 电商竞品监控 Agent 主入口"""

import os
import sys
import json
import logging
from pathlib import Path
from datetime import datetime
from typing import List, Dict

# 添加项目根目录到路径
project_root = Path(__file__).parent
sys.path.insert(0, str(project_root))

from src.agents.graph import CompetitorMonitoringGraph


def setup_logging(config: Dict):
    """配置日志"""
    log_config = config.get("logging", {})
    log_level = getattr(logging, log_config.get("level", "INFO"))
    log_file = log_config.get("file", "logs/competitor_monitor.log")

    # 确保日志目录存在
    log_path = Path(log_file)
    log_path.parent.mkdir(parents=True, exist_ok=True)

    # 配置日志格式
    logging.basicConfig(
        level=log_level,
        format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
        handlers=[
            logging.FileHandler(log_file, encoding='utf-8'),
            logging.StreamHandler()
        ]
    )

    return logging.getLogger(__name__)


def load_config(config_path: str = "config.json") -> Dict:
    """加载配置文件"""
    try:
        with open(config_path, 'r', encoding='utf-8') as f:
            return json.load(f)
    except FileNotFoundError:
        print(f"❌ 错误: 配置文件 {config_path} 不存在")
        sys.exit(1)
    except json.JSONDecodeError as e:
        print(f"❌ 错误: 配置文件格式错误 - {str(e)}")
        sys.exit(1)


def verify_environment(config: Dict):
    """验证环境变量"""
    required_env_vars = []

    # 检查 LLM API Key
    llm_config = config.get("llm", {})
    api_key_env = llm_config.get("api_key_env", "OPENAI_API_KEY")
    if not os.getenv(api_key_env):
        required_env_vars.append(api_key_env)

    if required_env_vars:
        print("⚠️  警告: 以下环境变量未设置:")
        for var in required_env_vars:
            print(f"  - {var}")
        print("\n请在 .env 文件中配置，或设置环境变量")
        print("示例: export OPENAI_API_KEY=your_api_key_here\n")
        sys.exit(1)


def ensure_directories(config: Dict):
    """确保必要的目录存在"""
    # 数据目录
    storage_path = config.get("storage", {}).get("path", "data/competitor_monitor.db")
    Path(storage_path).parent.mkdir(parents=True, exist_ok=True)

    # 日志目录
    log_file = config.get("logging", {}).get("file", "logs/competitor_monitor.log")
    Path(log_file).parent.mkdir(parents=True, exist_ok=True)


def run_monitoring_cycle(config: Dict, logger: logging.Logger) -> List[Dict]:
    """运行一轮监控循环"""
    products = config.get("monitoring", {}).get("products", [])

    if not products:
        logger.warning("配置文件中没有产品信息")
        return []

    # 统计总数
    total_monitors = sum(len(p.get("competitors", [])) for p in products)
    logger.info(f"开始监控 {len(products)} 个产品的 {total_monitors} 个竞品")

    # 创建监控 Agent
    graph = CompetitorMonitoringGraph(config)

    results = []

    # 遍历每个产品
    for product_config in products:
        product_id = product_config.get("product_id")
        my_sku = product_config.get("my_sku")
        competitors = product_config.get("competitors", [])

        logger.info(f"\n{'='*60}")
        logger.info(f"监控产品: {my_sku} (ID: {product_id})")
        logger.info(f"{'='*60}")

        # 遍历该产品的所有竞品
        for competitor in competitors:
            competitor_name = competitor.get("name")
            competitor_url = competitor.get("url")

            logger.info(f"\n→ 正在监控竞品: {competitor_name}")
            logger.info(f"  URL: {competitor_url}")

            try:
                # 运行监控工作流
                result = graph.run(product_config, competitor)

                if result.get("success"):
                    logger.info(f"✓ {competitor_name} 监控完成")
                else:
                    logger.error(f"✗ {competitor_name} 监控失败: {result.get('error')}")

                results.append(result)

            except Exception as e:
                logger.error(f"✗ {competitor_name} 监控异常: {str(e)}", exc_info=True)
                results.append({
                    "success": False,
                    "product_id": product_id,
                    "competitor_name": competitor_name,
                    "error": str(e)
                })

    return results


def print_summary(results: List[Dict], logger: logging.Logger, duration: float):
    """打印监控摘要"""
    total = len(results)
    success = sum(1 for r in results if r.get("success"))
    failed = total - success
    alert_sent = sum(1 for r in results if r.get("alert_sent"))

    print("\n")
    print("="*70)
    print("📊 监控摘要报告")
    print("="*70)
    print(f"总监控数: {total} 个竞品")
    print(f"✓ 成功: {success} 个")
    print(f"✗ 失败: {failed} 个")
    print(f"🔔 触发预警: {alert_sent} 个")
    print(f"⏱️  总耗时: {duration:.2f} 秒")
    print("="*70)

    # 详细结果
    if results:
        print("\n详细结果:\n")

        current_product = None
        for result in results:
            product_id = result.get("product_id")
            competitor_name = result.get("competitor_name", "未知")

            # 产品分组显示
            if product_id != current_product:
                current_product = product_id
                print(f"\n【产品 {product_id}】")

            if result.get("success"):
                analysis = result.get("analysis", {})
                current_data = result.get("current_data", {})

                status = "🔴 HIGH" if analysis.get("urgency") == "High" else \
                         "🟡 MEDIUM" if analysis.get("urgency") == "Medium" else "🟢 LOW"

                print(f"  {status} {competitor_name}")
                print(f"    价格: ¥{current_data.get('price', '?')} | "
                      f"库存: {current_data.get('stock_status', '?')} | "
                      f"变化: {analysis.get('change_type', '?')}")

                if analysis.get("insight"):
                    insight = analysis.get("insight", "")
                    if len(insight) > 80:
                        insight = insight[:80] + "..."
                    print(f"    💡 {insight}")

            else:
                print(f"  ✗ {competitor_name}: {result.get('error', '未知错误')}")

    print("\n" + "="*70 + "\n")


def main():
    """主函数"""
    print("\n" + "="*70)
    print("🚀 e-Ops 电商竞品监控 Agent")
    print("="*70)
    print("基于 LangGraph 的智能竞品监控系统 MVP")
    print()

    # 加载配置
    config = load_config()

    # 设置日志
    logger = setup_logging(config)
    logger.info("="*60)
    logger.info("e-Ops 竞品监控 Agent 启动")
    logger.info("="*60)

    # 显示项目信息
    project_info = config.get("project", {})
    print(f"项目: {project_info.get('name', 'N/A')}")
    print(f"版本: {project_info.get('version', 'N/A')}")
    print(f"用户: {project_info.get('persona', 'N/A')}")
    print()

    # 验证环境
    verify_environment(config)

    # 确保目录存在
    ensure_directories(config)

    # 执行监控
    print("开始监控...")
    print()

    start_time = datetime.now()
    results = run_monitoring_cycle(config, logger)
    end_time = datetime.now()
    duration = (end_time - start_time).total_seconds()

    # 打印摘要
    print_summary(results, logger, duration)

    # 记录完成
    logger.info("="*60)
    logger.info(f"监控完成，耗时: {duration:.2f} 秒")
    logger.info("="*60)

    # 输出文件位置
    print(f"📁 数据库: {config.get('storage', {}).get('path', 'data/competitor_monitor.db')}")
    print(f"📝 日志文件: {config.get('logging', {}).get('file', 'logs/competitor_monitor.log')}")
    print()


if __name__ == "__main__":
    # 加载 .env 文件（如果存在）
    try:
        from dotenv import load_dotenv
        load_dotenv()
    except ImportError:
        pass

    try:
        main()
    except KeyboardInterrupt:
        print("\n\n⚠️  程序被用户中断")
        sys.exit(0)
    except Exception as e:
        print(f"\n\n❌ 错误: {str(e)}")
        logging.error("程序异常退出", exc_info=True)
        sys.exit(1)
