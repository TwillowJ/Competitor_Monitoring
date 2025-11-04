"""Web API Server - FastAPI 后端服务"""

import os
import sys
import json
import logging
from pathlib import Path
from typing import List, Dict, Optional
from datetime import datetime, timedelta
from fastapi import FastAPI, HTTPException, BackgroundTasks
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from fastapi.responses import FileResponse, JSONResponse
from pydantic import BaseModel
import sqlite3

# 添加项目根目录到路径
project_root = Path(__file__).parent.parent.parent
sys.path.insert(0, str(project_root))

from src.agents.graph import CompetitorMonitoringGraph

logger = logging.getLogger(__name__)

app = FastAPI(title="电商竞品监控系统", version="0.1.0")

# 配置 CORS
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# 全局配置
CONFIG_PATH = project_root / "config.json"


# ========== Pydantic 模型定义 ==========

class CompetitorConfig(BaseModel):
    name: str
    url: str
    notes: Optional[str] = ""


class AlertRules(BaseModel):
    price_change_threshold: float = 0.05
    stock_low_threshold: int = 100
    promo_keywords: List[str] = []


class ProductConfig(BaseModel):
    product_id: str
    my_sku: str
    my_price: float
    cost_baseline: float
    competitors: List[CompetitorConfig]
    alert_rules: Optional[AlertRules] = None


class ProductUpdate(BaseModel):
    my_sku: Optional[str] = None
    my_price: Optional[float] = None
    cost_baseline: Optional[float] = None
    alert_rules: Optional[AlertRules] = None


class MonitorRequest(BaseModel):
    product_ids: Optional[List[str]] = None


# ========== 辅助函数 ==========

def load_config() -> Dict:
    """加载配置文件"""
    try:
        with open(CONFIG_PATH, 'r', encoding='utf-8') as f:
            return json.load(f)
    except Exception as e:
        logger.error(f"加载配置失败: {e}")
        raise HTTPException(status_code=500, detail=f"配置加载失败: {str(e)}")


def save_config(config: Dict) -> bool:
    """保存配置文件"""
    try:
        with open(CONFIG_PATH, 'w', encoding='utf-8') as f:
            json.dump(config, f, ensure_ascii=False, indent=2)
        return True
    except Exception as e:
        logger.error(f"保存配置失败: {e}")
        return False


def get_db_connection():
    """获取数据库连接"""
    config = load_config()
    db_path = config.get("storage", {}).get("path", "data/competitor_monitor.db")
    return sqlite3.connect(db_path)


# ========== 启动事件 ==========

@app.on_event("startup")
async def startup_event():
    """启动时初始化"""
    logger.info("API 服务器启动中...")
    # 挂载静态文件
    static_dir = project_root / "src" / "web"
    if static_dir.exists():
        app.mount("/static", StaticFiles(directory=str(static_dir)), name="static")


@app.get("/")
async def root():
    """首页 - 返回前端界面"""
    index_file = project_root / "src" / "web" / "index.html"
    if index_file.exists():
        return FileResponse(str(index_file))
    return {"message": "电商竞品监控系统 API", "version": "0.1.0", "docs": "/docs"}


# ========== 配置管理 API ==========

@app.get("/api/config")
async def get_config():
    """获取完整配置"""
    config = load_config()
    return JSONResponse(content=config)


@app.get("/api/products")
async def get_products():
    """获取所有产品配置"""
    config = load_config()
    products = config.get("monitoring", {}).get("products", [])
    return JSONResponse(content={"products": products, "count": len(products)})


@app.get("/api/products/{product_id}")
async def get_product(product_id: str):
    """获取单个产品配置"""
    config = load_config()
    products = config.get("monitoring", {}).get("products", [])

    for product in products:
        if product.get("product_id") == product_id:
            return JSONResponse(content=product)

    raise HTTPException(status_code=404, detail="产品不存在")


@app.post("/api/products")
async def create_product(product: ProductConfig):
    """创建新产品配置"""
    config = load_config()
    products = config.get("monitoring", {}).get("products", [])

    # 检查是否已存在
    if any(p.get("product_id") == product.product_id for p in products):
        raise HTTPException(status_code=400, detail="产品 ID 已存在")

    # 添加新产品
    new_product = product.dict()
    if new_product.get("alert_rules") is None:
        new_product["alert_rules"] = {
            "price_change_threshold": 0.05,
            "stock_low_threshold": 100,
            "promo_keywords": ["促销", "满减", "折扣", "买赠"]
        }

    products.append(new_product)
    config["monitoring"]["products"] = products

    if save_config(config):
        return JSONResponse(content={"message": "产品创建成功", "product_id": product.product_id})
    else:
        raise HTTPException(status_code=500, detail="保存配置失败")


@app.put("/api/products/{product_id}")
async def update_product(product_id: str, update: ProductUpdate):
    """更新产品配置（部分更新）"""
    config = load_config()
    products = config.get("monitoring", {}).get("products", [])

    # 查找并更新
    for i, p in enumerate(products):
        if p.get("product_id") == product_id:
            # 只更新提供的字段
            update_data = update.dict(exclude_unset=True)
            for key, value in update_data.items():
                products[i][key] = value

            config["monitoring"]["products"] = products

            if save_config(config):
                return JSONResponse(content={"message": "产品更新成功", "product": products[i]})
            else:
                raise HTTPException(status_code=500, detail="保存配置失败")

    raise HTTPException(status_code=404, detail="产品不存在")


@app.delete("/api/products/{product_id}")
async def delete_product(product_id: str):
    """删除产品配置"""
    config = load_config()
    products = config.get("monitoring", {}).get("products", [])

    # 查找并删除
    original_length = len(products)
    products = [p for p in products if p.get("product_id") != product_id]

    if len(products) == original_length:
        raise HTTPException(status_code=404, detail="产品不存在")

    config["monitoring"]["products"] = products

    if save_config(config):
        return JSONResponse(content={"message": "产品删除成功"})
    else:
        raise HTTPException(status_code=500, detail="保存配置失败")


# ========== 竞品管理 API ==========

@app.get("/api/products/{product_id}/competitors")
async def get_competitors(product_id: str):
    """获取产品的所有竞品"""
    config = load_config()
    products = config.get("monitoring", {}).get("products", [])

    for product in products:
        if product.get("product_id") == product_id:
            competitors = product.get("competitors", [])
            return JSONResponse(content={"competitors": competitors, "count": len(competitors)})

    raise HTTPException(status_code=404, detail="产品不存在")


@app.post("/api/products/{product_id}/competitors")
async def add_competitor(product_id: str, competitor: CompetitorConfig):
    """为产品添加竞品"""
    config = load_config()
    products = config.get("monitoring", {}).get("products", [])

    for i, product in enumerate(products):
        if product.get("product_id") == product_id:
            competitors = product.get("competitors", [])

            # 检查竞品名称是否已存在
            if any(c.get("name") == competitor.name for c in competitors):
                raise HTTPException(status_code=400, detail="竞品名称已存在")

            competitors.append(competitor.dict())
            products[i]["competitors"] = competitors
            config["monitoring"]["products"] = products

            if save_config(config):
                return JSONResponse(content={"message": "竞品添加成功", "competitor": competitor.dict()})
            else:
                raise HTTPException(status_code=500, detail="保存配置失败")

    raise HTTPException(status_code=404, detail="产品不存在")


@app.put("/api/products/{product_id}/competitors/{competitor_name}")
async def update_competitor(product_id: str, competitor_name: str, competitor: CompetitorConfig):
    """更新竞品配置"""
    config = load_config()
    products = config.get("monitoring", {}).get("products", [])

    for i, product in enumerate(products):
        if product.get("product_id") == product_id:
            competitors = product.get("competitors", [])

            for j, comp in enumerate(competitors):
                if comp.get("name") == competitor_name:
                    competitors[j] = competitor.dict()
                    products[i]["competitors"] = competitors
                    config["monitoring"]["products"] = products

                    if save_config(config):
                        return JSONResponse(content={"message": "竞品更新成功", "competitor": competitor.dict()})
                    else:
                        raise HTTPException(status_code=500, detail="保存配置失败")

            raise HTTPException(status_code=404, detail="竞品不存在")

    raise HTTPException(status_code=404, detail="产品不存在")


@app.delete("/api/products/{product_id}/competitors/{competitor_name}")
async def delete_competitor(product_id: str, competitor_name: str):
    """删除竞品"""
    config = load_config()
    products = config.get("monitoring", {}).get("products", [])

    for i, product in enumerate(products):
        if product.get("product_id") == product_id:
            competitors = product.get("competitors", [])
            original_length = len(competitors)

            competitors = [c for c in competitors if c.get("name") != competitor_name]

            if len(competitors) == original_length:
                raise HTTPException(status_code=404, detail="竞品不存在")

            products[i]["competitors"] = competitors
            config["monitoring"]["products"] = products

            if save_config(config):
                return JSONResponse(content={"message": "竞品删除成功"})
            else:
                raise HTTPException(status_code=500, detail="保存配置失败")

    raise HTTPException(status_code=404, detail="产品不存在")


# ========== 监控数据 API ==========

@app.get("/api/monitoring/history")
async def get_monitoring_history(
    product_id: Optional[str] = None,
    competitor_name: Optional[str] = None,
    days: int = 7,
    limit: int = 100
):
    """获取监控历史数据"""
    try:
        conn = get_db_connection()
        cursor = conn.cursor()

        # 构建查询
        query = "SELECT * FROM monitoring_history WHERE 1=1"
        params = []

        if product_id:
            query += " AND product_id = ?"
            params.append(product_id)

        if competitor_name:
            query += " AND competitor_name = ?"
            params.append(competitor_name)

        if days:
            cutoff_date = (datetime.now() - timedelta(days=days)).isoformat()
            query += " AND timestamp >= ?"
            params.append(cutoff_date)

        query += " ORDER BY timestamp DESC LIMIT ?"
        params.append(limit)

        cursor.execute(query, params)
        columns = [description[0] for description in cursor.description]
        rows = cursor.fetchall()
        conn.close()

        # 转换为字典列表
        results = []
        for row in rows:
            results.append(dict(zip(columns, row)))

        return JSONResponse(content={"data": results, "count": len(results)})

    except Exception as e:
        logger.error(f"查询历史数据失败: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@app.get("/api/monitoring/latest")
async def get_latest_monitoring():
    """获取每个竞品的最新监控数据"""
    try:
        conn = get_db_connection()
        cursor = conn.cursor()

        # 获取每个产品-竞品组合的最新记录
        query = """
        SELECT m1.*
        FROM monitoring_history m1
        INNER JOIN (
            SELECT product_id, competitor_name, MAX(timestamp) as max_timestamp
            FROM monitoring_history
            GROUP BY product_id, competitor_name
        ) m2
        ON m1.product_id = m2.product_id
        AND m1.competitor_name = m2.competitor_name
        AND m1.timestamp = m2.max_timestamp
        ORDER BY m1.timestamp DESC
        """

        cursor.execute(query)
        columns = [description[0] for description in cursor.description]
        rows = cursor.fetchall()
        conn.close()

        results = []
        for row in rows:
            results.append(dict(zip(columns, row)))

        return JSONResponse(content={"data": results, "count": len(results)})

    except Exception as e:
        logger.error(f"查询最新数据失败: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@app.get("/api/monitoring/trends/{product_id}/{competitor_name}")
async def get_price_trends(product_id: str, competitor_name: str, days: int = 30):
    """获取价格趋势数据"""
    try:
        conn = get_db_connection()
        cursor = conn.cursor()

        cutoff_date = (datetime.now() - timedelta(days=days)).isoformat()

        cursor.execute("""
            SELECT timestamp, price, stock_status, promo_text, sales_volume, review_count, rating
            FROM monitoring_history
            WHERE product_id = ? AND competitor_name = ? AND timestamp >= ?
            ORDER BY timestamp ASC
        """, (product_id, competitor_name, cutoff_date))

        columns = ['timestamp', 'price', 'stock_status', 'promo_text', 'sales_volume', 'review_count', 'rating']
        rows = cursor.fetchall()
        conn.close()

        results = []
        for row in rows:
            results.append(dict(zip(columns, row)))

        return JSONResponse(content={"data": results, "count": len(results)})

    except Exception as e:
        logger.error(f"获取趋势数据失败: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@app.get("/api/monitoring/stats")
async def get_monitoring_stats():
    """获取监控统计信息"""
    try:
        conn = get_db_connection()
        cursor = conn.cursor()

        stats = {}

        # 总监控数
        cursor.execute("SELECT COUNT(DISTINCT product_id) as product_count FROM monitoring_history")
        result = cursor.fetchone()
        stats["total_products"] = result[0] if result else 0

        cursor.execute("SELECT COUNT(DISTINCT competitor_name) as competitor_count FROM monitoring_history")
        result = cursor.fetchone()
        stats["total_competitors"] = result[0] if result else 0

        cursor.execute("SELECT COUNT(*) as total_records FROM monitoring_history")
        result = cursor.fetchone()
        stats["total_records"] = result[0] if result else 0

        # 最近 24 小时的监控数
        cutoff = (datetime.now() - timedelta(hours=24)).isoformat()
        cursor.execute("SELECT COUNT(*) FROM monitoring_history WHERE timestamp >= ?", (cutoff,))
        result = cursor.fetchone()
        stats["records_last_24h"] = result[0] if result else 0

        conn.close()

        return JSONResponse(content=stats)

    except Exception as e:
        logger.error(f"获取统计信息失败: {e}")
        raise HTTPException(status_code=500, detail=str(e))


# ========== 监控执行 API ==========

@app.post("/api/monitoring/run")
async def run_monitoring(request: MonitorRequest, background_tasks: BackgroundTasks):
    """触发监控任务（异步）"""
    try:
        config = load_config()
        products = config.get("monitoring", {}).get("products", [])

        # 过滤要监控的产品
        if request.product_ids:
            products = [p for p in products if p.get("product_id") in request.product_ids]

        if not products:
            raise HTTPException(status_code=400, detail="没有要监控的产品")

        # 在后台执行监控
        background_tasks.add_task(execute_monitoring, products, config)

        total_competitors = sum(len(p.get("competitors", [])) for p in products)

        return JSONResponse(content={
            "message": "监控任务已启动",
            "products_count": len(products),
            "competitors_count": total_competitors
        })

    except Exception as e:
        logger.error(f"启动监控失败: {e}")
        raise HTTPException(status_code=500, detail=str(e))


def execute_monitoring(products: List[Dict], config: Dict):
    """执行监控（后台任务）"""
    try:
        logger.info(f"开始执行监控，共 {len(products)} 个产品")
        graph = CompetitorMonitoringGraph(config)

        for product_config in products:
            competitors = product_config.get("competitors", [])
            for competitor in competitors:
                try:
                    result = graph.run(product_config, competitor)
                    if result.get("success"):
                        logger.info(f"✓ {competitor['name']} 监控完成")
                    else:
                        logger.error(f"✗ {competitor['name']} 监控失败: {result.get('error')}")
                except Exception as e:
                    logger.error(f"监控异常: {e}", exc_info=True)

        logger.info("监控任务完成")

    except Exception as e:
        logger.error(f"监控执行失败: {e}", exc_info=True)


# ========== 健康检查 ==========

@app.get("/api/health")
async def health_check():
    """健康检查"""
    return JSONResponse(content={
        "status": "healthy",
        "timestamp": datetime.now().isoformat()
    })


if __name__ == "__main__":
    import uvicorn

    # 设置日志
    logging.basicConfig(
        level=logging.INFO,
        format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
    )

    # 加载环境变量
    try:
        from dotenv import load_dotenv
        load_dotenv()
    except ImportError:
        pass

    print("="*60)
    print("🚀 电商竞品监控系统 Web API 服务器")
    print("="*60)
    print("API 文档: http://localhost:8080/docs")
    print("前端界面: http://localhost:8080")
    print("="*60)

    uvicorn.run(app, host="0.0.0.0", port=8080, log_level="info")
