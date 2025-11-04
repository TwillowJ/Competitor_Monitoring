"""电商竞品监控系统 - Streamlit 界面"""

import streamlit as st
import json
import sqlite3
import pandas as pd
from pathlib import Path
from datetime import datetime, timedelta
import sys
import os

# 加载环境变量
from dotenv import load_dotenv
load_dotenv()

# 添加项目路径
project_root = Path(__file__).parent
sys.path.insert(0, str(project_root))

from src.agents.graph import CompetitorMonitoringGraph

# 页面配置
st.set_page_config(
    page_title="电商竞品监控系统",
    page_icon="🛒",
    layout="wide",
    initial_sidebar_state="expanded"
)

# 全局变量
CONFIG_PATH = project_root / "config.json"


# ========== 工具函数 ==========

@st.cache_data(ttl=60)
def load_config():
    """加载配置文件"""
    with open(CONFIG_PATH, 'r', encoding='utf-8') as f:
        return json.load(f)


def save_config(config):
    """保存配置文件"""
    with open(CONFIG_PATH, 'w', encoding='utf-8') as f:
        json.dump(config, f, ensure_ascii=False, indent=2)
    st.cache_data.clear()


def get_db_connection():
    """获取数据库连接"""
    config = load_config()
    db_path = config.get("storage", {}).get("path", "data/competitor_monitor.db")
    return sqlite3.connect(db_path)


@st.cache_data(ttl=60)
def get_stats():
    """获取统计信息"""
    conn = get_db_connection()
    cursor = conn.cursor()

    stats = {}

    cursor.execute("SELECT COUNT(DISTINCT product_id) FROM monitoring_history")
    stats["products"] = cursor.fetchone()[0] or 0

    cursor.execute("SELECT COUNT(DISTINCT competitor_name) FROM monitoring_history")
    stats["competitors"] = cursor.fetchone()[0] or 0

    cursor.execute("SELECT COUNT(*) FROM monitoring_history")
    stats["records"] = cursor.fetchone()[0] or 0

    cutoff = (datetime.now() - timedelta(hours=24)).isoformat()
    cursor.execute("SELECT COUNT(*) FROM monitoring_history WHERE timestamp >= ?", (cutoff,))
    stats["last_24h"] = cursor.fetchone()[0] or 0

    conn.close()
    return stats


@st.cache_data(ttl=60)
def get_latest_data():
    """获取最新监控数据"""
    conn = get_db_connection()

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

    df = pd.read_sql_query(query, conn)
    conn.close()
    return df


@st.cache_data(ttl=60)
def get_history_data(days=7):
    """获取历史数据"""
    conn = get_db_connection()
    cutoff_date = (datetime.now() - timedelta(days=days)).isoformat()

    query = """
    SELECT * FROM monitoring_history
    WHERE timestamp >= ?
    ORDER BY timestamp DESC
    LIMIT 200
    """

    df = pd.read_sql_query(query, conn, params=(cutoff_date,))
    conn.close()
    return df


def run_monitoring():
    """执行监控任务"""
    config = load_config()
    products = config.get("monitoring", {}).get("products", [])

    if not products:
        st.error("没有配置产品")
        return

    progress_bar = st.progress(0)
    status_text = st.empty()

    graph = CompetitorMonitoringGraph(config)

    total_tasks = sum(len(p.get("competitors", [])) for p in products)
    completed = 0

    for product_config in products:
        competitors = product_config.get("competitors", [])
        for competitor in competitors:
            status_text.text(f"正在监控: {competitor['name']}")

            try:
                result = graph.run(product_config, competitor)
                if result.get("success"):
                    st.success(f"✓ {competitor['name']} 监控完成")
                else:
                    st.error(f"✗ {competitor['name']} 监控失败: {result.get('error')}")
            except Exception as e:
                st.error(f"✗ {competitor['name']} 异常: {str(e)}")

            completed += 1
            progress_bar.progress(completed / total_tasks)

    status_text.text("监控完成！")
    st.cache_data.clear()


# ========== 主界面 ==========

st.title("🛒 电商竞品监控系统")
st.markdown("---")

# 侧边栏导航
page = st.sidebar.radio(
    "导航",
    ["📊 数据仪表板", "📦 产品管理", "🏪 竞品管理", "📈 历史数据"],
    label_visibility="collapsed"
)

# ========== 数据仪表板 ==========

if page == "📊 数据仪表板":
    st.header("📊 数据仪表板")

    # 统计卡片
    stats = get_stats()
    col1, col2, col3, col4 = st.columns(4)

    with col1:
        st.metric("监控产品数", stats["products"])
    with col2:
        st.metric("监控竞品数", stats["competitors"])
    with col3:
        st.metric("历史记录数", stats["records"])
    with col4:
        st.metric("24小时监控", stats["last_24h"])

    st.markdown("---")

    # 快速操作
    col1, col2 = st.columns([1, 5])
    with col1:
        if st.button("🔄 立即执行监控", use_container_width=True, type="primary"):
            with st.spinner("监控中..."):
                run_monitoring()
    with col2:
        if st.button("♻️ 刷新数据", use_container_width=True):
            st.cache_data.clear()
            st.rerun()

    st.markdown("---")

    # 最新监控数据
    st.subheader("📋 最新监控数据")

    df = get_latest_data()

    if df.empty:
        st.info("暂无监控数据，点击上方按钮执行首次监控")
    else:
        # 只显示关键列
        display_df = df[[
            'product_id', 'competitor_name', 'price',
            'stock_status', 'promo_text', 'timestamp'
        ]].copy()

        display_df['timestamp'] = pd.to_datetime(display_df['timestamp']).dt.strftime('%Y-%m-%d %H:%M')
        display_df['price'] = display_df['price'].apply(lambda x: f"¥{x:.2f}" if pd.notna(x) else "-")

        display_df.columns = ['产品ID', '竞品名称', '价格', '库存', '促销', '更新时间']

        st.dataframe(
            display_df,
            use_container_width=True,
            hide_index=True
        )

# ========== 产品管理 ==========

elif page == "📦 产品管理":
    st.header("📦 产品管理")

    config = load_config()
    products = config.get("monitoring", {}).get("products", [])

    # 添加产品按钮
    if st.button("➕ 添加产品", type="primary"):
        st.session_state.show_add_product = True

    # 添加产品表单
    if st.session_state.get("show_add_product"):
        with st.form("add_product_form"):
            st.subheader("添加新产品")

            col1, col2 = st.columns(2)
            with col1:
                product_id = st.text_input("产品ID *", placeholder="例: SKU_002")
                my_sku = st.text_input("产品名称 *", placeholder="例: 咖啡礼盒装")
                my_price = st.number_input("我方售价 (元) *", min_value=0.0, value=99.0, step=0.01)

            with col2:
                cost_baseline = st.number_input("成本底线 (元) *", min_value=0.0, value=75.0, step=0.01)
                price_threshold = st.number_input("价格变动阈值 (%)", min_value=0, value=5, step=1)
                stock_threshold = st.number_input("库存预警线", min_value=0, value=100, step=10)

            col1, col2 = st.columns(2)
            with col1:
                if st.form_submit_button("保存", use_container_width=True, type="primary"):
                    if product_id and my_sku and my_price and cost_baseline:
                        # 检查是否已存在
                        if any(p.get("product_id") == product_id for p in products):
                            st.error(f"产品ID {product_id} 已存在")
                        else:
                            new_product = {
                                "product_id": product_id,
                                "my_sku": my_sku,
                                "my_price": my_price,
                                "cost_baseline": cost_baseline,
                                "competitors": [],
                                "alert_rules": {
                                    "price_change_threshold": price_threshold / 100,
                                    "stock_low_threshold": stock_threshold,
                                    "promo_keywords": ["促销", "满减", "折扣", "买赠"]
                                }
                            }
                            products.append(new_product)
                            config["monitoring"]["products"] = products
                            save_config(config)
                            st.success("产品添加成功！")
                            st.session_state.show_add_product = False
                            st.rerun()
                    else:
                        st.error("请填写所有必填项")

            with col2:
                if st.form_submit_button("取消", use_container_width=True):
                    st.session_state.show_add_product = False
                    st.rerun()

    st.markdown("---")

    # 产品列表
    if not products:
        st.info("暂无产品，点击上方按钮添加产品")
    else:
        for i, product in enumerate(products):
            with st.expander(f"📦 {product['my_sku']}", expanded=True):
                col1, col2, col3, col4 = st.columns(4)

                with col1:
                    st.metric("产品ID", product['product_id'])
                with col2:
                    st.metric("我方售价", f"¥{product['my_price']:.2f}")
                with col3:
                    st.metric("成本底线", f"¥{product['cost_baseline']:.2f}")
                with col4:
                    st.metric("竞品数", len(product.get('competitors', [])))

                # 编辑和删除按钮
                col1, col2, col3 = st.columns([2, 1, 1])

                with col2:
                    if st.button("✏️ 编辑", key=f"edit_{i}", use_container_width=True):
                        st.session_state[f"editing_{i}"] = True
                        st.rerun()

                with col3:
                    if st.button("🗑️ 删除", key=f"delete_{i}", use_container_width=True, type="secondary"):
                        products.pop(i)
                        config["monitoring"]["products"] = products
                        save_config(config)
                        st.success("产品已删除")
                        st.rerun()

                # 编辑表单
                if st.session_state.get(f"editing_{i}"):
                    with st.form(f"edit_form_{i}"):
                        st.subheader("编辑产品")

                        col1, col2 = st.columns(2)
                        with col1:
                            new_sku = st.text_input("产品名称", value=product['my_sku'])
                            new_price = st.number_input("我方售价", value=float(product['my_price']), step=0.01)
                        with col2:
                            new_cost = st.number_input("成本底线", value=float(product['cost_baseline']), step=0.01)
                            new_threshold = st.number_input(
                                "价格变动阈值 (%)",
                                value=int(product.get('alert_rules', {}).get('price_change_threshold', 0.05) * 100)
                            )

                        col1, col2 = st.columns(2)
                        with col1:
                            if st.form_submit_button("保存", use_container_width=True, type="primary"):
                                products[i]['my_sku'] = new_sku
                                products[i]['my_price'] = new_price
                                products[i]['cost_baseline'] = new_cost
                                if 'alert_rules' not in products[i]:
                                    products[i]['alert_rules'] = {}
                                products[i]['alert_rules']['price_change_threshold'] = new_threshold / 100

                                config["monitoring"]["products"] = products
                                save_config(config)
                                st.success("产品更新成功！")
                                st.session_state[f"editing_{i}"] = False
                                st.rerun()

                        with col2:
                            if st.form_submit_button("取消", use_container_width=True):
                                st.session_state[f"editing_{i}"] = False
                                st.rerun()

# ========== 竞品管理 ==========

elif page == "🏪 竞品管理":
    st.header("🏪 竞品管理")

    config = load_config()
    products = config.get("monitoring", {}).get("products", [])

    if not products:
        st.info("请先在产品管理中添加产品")
    else:
        for prod_idx, product in enumerate(products):
            st.subheader(f"📦 {product['my_sku']}")

            competitors = product.get("competitors", [])

            # 添加竞品按钮
            if st.button(f"➕ 添加竞品", key=f"add_comp_{prod_idx}", type="primary"):
                st.session_state[f"show_add_comp_{prod_idx}"] = True

            # 添加竞品表单
            if st.session_state.get(f"show_add_comp_{prod_idx}"):
                with st.form(f"add_comp_form_{prod_idx}"):
                    st.write("**添加新竞品**")

                    comp_name = st.text_input("竞品名称 *", placeholder="例: 竞品B旗舰店")
                    comp_url = st.text_input("竞品URL *", placeholder="https://...")
                    comp_notes = st.text_area("备注", placeholder="可选")

                    col1, col2 = st.columns(2)
                    with col1:
                        if st.form_submit_button("保存", use_container_width=True, type="primary"):
                            if comp_name and comp_url:
                                if any(c.get("name") == comp_name for c in competitors):
                                    st.error("竞品名称已存在")
                                else:
                                    competitors.append({
                                        "name": comp_name,
                                        "url": comp_url,
                                        "notes": comp_notes
                                    })
                                    products[prod_idx]["competitors"] = competitors
                                    config["monitoring"]["products"] = products
                                    save_config(config)
                                    st.success("竞品添加成功！")
                                    st.session_state[f"show_add_comp_{prod_idx}"] = False
                                    st.rerun()
                            else:
                                st.error("请填写竞品名称和URL")

                    with col2:
                        if st.form_submit_button("取消", use_container_width=True):
                            st.session_state[f"show_add_comp_{prod_idx}"] = False
                            st.rerun()

            # 竞品列表
            if not competitors:
                st.info("暂无竞品，点击上方按钮添加")
            else:
                for comp_idx, comp in enumerate(competitors):
                    with st.container():
                        col1, col2, col3 = st.columns([3, 1, 1])

                        with col1:
                            st.write(f"**🏪 {comp['name']}**")
                            st.caption(f"URL: {comp['url']}")
                            if comp.get('notes'):
                                st.caption(f"备注: {comp['notes']}")

                        with col2:
                            if st.button("✏️", key=f"edit_comp_{prod_idx}_{comp_idx}", use_container_width=True):
                                st.session_state[f"editing_comp_{prod_idx}_{comp_idx}"] = True
                                st.rerun()

                        with col3:
                            if st.button("🗑️", key=f"del_comp_{prod_idx}_{comp_idx}", use_container_width=True):
                                competitors.pop(comp_idx)
                                products[prod_idx]["competitors"] = competitors
                                config["monitoring"]["products"] = products
                                save_config(config)
                                st.success("竞品已删除")
                                st.rerun()

                        # 编辑竞品表单
                        if st.session_state.get(f"editing_comp_{prod_idx}_{comp_idx}"):
                            with st.form(f"edit_comp_form_{prod_idx}_{comp_idx}"):
                                st.write("**编辑竞品**")

                                new_name = st.text_input("竞品名称", value=comp['name'])
                                new_url = st.text_input("竞品URL", value=comp['url'])
                                new_notes = st.text_area("备注", value=comp.get('notes', ''))

                                col1, col2 = st.columns(2)
                                with col1:
                                    if st.form_submit_button("保存", use_container_width=True, type="primary"):
                                        competitors[comp_idx] = {
                                            "name": new_name,
                                            "url": new_url,
                                            "notes": new_notes
                                        }
                                        products[prod_idx]["competitors"] = competitors
                                        config["monitoring"]["products"] = products
                                        save_config(config)
                                        st.success("竞品更新成功！")
                                        st.session_state[f"editing_comp_{prod_idx}_{comp_idx}"] = False
                                        st.rerun()

                                with col2:
                                    if st.form_submit_button("取消", use_container_width=True):
                                        st.session_state[f"editing_comp_{prod_idx}_{comp_idx}"] = False
                                        st.rerun()

                        st.markdown("---")

            st.markdown("---")

# ========== 历史数据 ==========

elif page == "📈 历史数据":
    st.header("📈 历史数据")

    # 时间范围选择
    days = st.selectbox("时间范围", [1, 3, 7, 30], index=2, format_func=lambda x: f"最近 {x} 天")

    df = get_history_data(days)

    if df.empty:
        st.info("暂无历史数据")
    else:
        # 格式化显示
        display_df = df[[
            'timestamp', 'product_id', 'competitor_name',
            'price', 'stock_status', 'promo_text',
            'sales_volume', 'review_count', 'rating'
        ]].copy()

        display_df['timestamp'] = pd.to_datetime(display_df['timestamp']).dt.strftime('%Y-%m-%d %H:%M')
        display_df['price'] = display_df['price'].apply(lambda x: f"¥{x:.2f}" if pd.notna(x) else "-")

        display_df.columns = [
            '时间', '产品ID', '竞品名称', '价格',
            '库存', '促销', '销量', '评论数', '评分'
        ]

        st.dataframe(
            display_df,
            use_container_width=True,
            hide_index=True
        )

        st.download_button(
            label="📥 导出 CSV",
            data=display_df.to_csv(index=False, encoding='utf-8-sig').encode('utf-8-sig'),
            file_name=f"competitor_monitor_{datetime.now().strftime('%Y%m%d')}.csv",
            mime="text/csv"
        )

# ========== 侧边栏信息 ==========

st.sidebar.markdown("---")
st.sidebar.info("""
**使用说明**

1. 📊 仪表板 - 查看监控统计和执行监控
2. 📦 产品管理 - 添加/编辑产品和价格
3. 🏪 竞品管理 - 添加/修改竞品URL
4. 📈 历史数据 - 查看监控记录

**快捷操作**
- 添加产品后才能添加竞品
- 修改竞品URL后立即生效
- 支持导出历史数据
""")

st.sidebar.markdown("---")
st.sidebar.caption("电商竞品监控系统 v0.1.0")
