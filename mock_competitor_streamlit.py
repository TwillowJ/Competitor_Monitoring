"""可控竞品模拟页面 - Streamlit 版本"""

import streamlit as st
import json
from pathlib import Path
from datetime import datetime
import os

# 加载环境变量（如果有的话）
try:
    from dotenv import load_dotenv
    load_dotenv()
except ImportError:
    pass

# 页面配置
st.set_page_config(
    page_title="竞品A旗舰店 - 模拟页面",
    page_icon="🏪",
    layout="wide"
)

# 数据文件路径
DATA_FILE = Path(__file__).parent / "data" / "mock_competitor_data.json"

# 默认数据
DEFAULT_DATA = {
    "product_name": "竞品A 精选坚果礼盒装（30包）",
    "price": 99.0,
    "original_price": 129.0,
    "stock_status": "有货",
    "stock_count": 9876,
    "promo_text": "限时特惠，满300减30",
    "sales_volume": 12580,
    "review_count": 3456,
    "rating": 4.8,
    "description": "精选优质坚果，健康美味，送礼佳品。包含核桃、腰果、杏仁、开心果等多种坚果，营养丰富。",
    "last_updated": datetime.now().isoformat()
}


def load_data():
    """加载商品数据"""
    if DATA_FILE.exists():
        with open(DATA_FILE, 'r', encoding='utf-8') as f:
            return json.load(f)
    else:
        DATA_FILE.parent.mkdir(parents=True, exist_ok=True)
        save_data(DEFAULT_DATA)
        return DEFAULT_DATA


def save_data(data):
    """保存商品数据"""
    data['last_updated'] = datetime.now().isoformat()
    with open(DATA_FILE, 'w', encoding='utf-8') as f:
        json.dump(data, f, ensure_ascii=False, indent=2)


def apply_scenario(scenario_name):
    """应用预设场景"""
    data = load_data()

    scenarios = {
        '💰 降价促销': {
            'price': 79.9,
            'promo_text': '限时大促！满200减50，满300减80',
            'description': '年终大促，超值优惠，抢完即止！精选坚果礼盒，买到就是赚到！'
        },
        '📦 库存告急': {
            'stock_status': '库存紧张',
            'stock_count': 58,
            'promo_text': '库存告急，仅剩少量，欲购从速'
        },
        '🔥 爆款热卖': {
            'sales_volume': data['sales_volume'] + 2000,
            'review_count': data['review_count'] + 500,
            'rating': 4.9,
            'promo_text': '🔥 热卖爆款，月销破万，好评如潮'
        },
        '🎉 新促销活动': {
            'promo_text': '双11预热！买2送1，第3件0元，前100名送精美礼品',
            'price': 89.9,
            'description': '双11预热活动开启！超值组合，优惠叠加，错过等一年！'
        },
        '⬆️ 涨价': {
            'price': 119.0,
            'promo_text': '原材料上涨，价格调整',
            'original_price': 149.0
        },
        '❌ 缺货': {
            'stock_status': '缺货',
            'stock_count': 0,
            'promo_text': '商品暂时缺货，敬请期待补货'
        },
        '🆕 预售': {
            'stock_status': '预售',
            'stock_count': 5000,
            'promo_text': '新品预售，预计7天后发货，预售价优惠10元',
            'price': data['price'] - 10
        }
    }

    if scenario_name in scenarios:
        data.update(scenarios[scenario_name])
        save_data(data)
        st.success(f"✅ 已应用场景：{scenario_name}")
        st.rerun()


# 加载数据
if 'data' not in st.session_state:
    st.session_state.data = load_data()

data = st.session_state.data

# ========== 页面标题 ==========
st.title("🏪 竞品A旗舰店 - 可控模拟页面")
st.markdown("---")

# ========== 两栏布局 ==========
col1, col2 = st.columns([1.2, 1])

# ========== 左侧：商品展示 ==========
with col1:
    st.header("📱 商品页面展示")

    # 商品信息容器
    with st.container():
        # 商品名称
        st.markdown(f"### {data['product_name']}")

        # 价格区域
        price_col1, price_col2 = st.columns([1, 2])
        with price_col1:
            st.markdown("#### 促销价")
            st.markdown(f"<h1 style='color: #ff4757; margin: 0;'>¥{data['price']}</h1>", unsafe_allow_html=True)
        with price_col2:
            st.markdown("#### 原价")
            st.markdown(f"<p style='color: #999; text-decoration: line-through; font-size: 24px;'>¥{data['original_price']}</p>", unsafe_allow_html=True)

        st.markdown("---")

        # 信息网格
        info_col1, info_col2, info_col3, info_col4 = st.columns(4)

        with info_col1:
            st.metric("库存状态", data['stock_status'])

        with info_col2:
            st.metric("库存数量", f"{data['stock_count']} 件")

        with info_col3:
            st.metric("销量", f"{data['sales_volume']} 件")

        with info_col4:
            st.metric("评价数", f"{data['review_count']} 条")

        # 评分
        st.markdown(f"**综合评分**: ⭐ {data['rating']} 分")

        # 促销信息
        if data['promo_text']:
            st.info(f"🎉 {data['promo_text']}")

        # 商品描述
        st.markdown("**商品描述**")
        st.write(data['description'])

        # 更新时间
        st.caption(f"最后更新: {data['last_updated']}")

# ========== 右侧：控制面板 ==========
with col2:
    st.header("⚙️ 动态控制面板")

    # 标签页
    tab1, tab2 = st.tabs(["手动修改", "快速场景"])

    # ========== Tab 1: 手动修改 ==========
    with tab1:
        with st.form("update_form"):
            st.subheader("修改商品信息")

            product_name = st.text_input("商品名称", value=data['product_name'])

            col1, col2 = st.columns(2)
            with col1:
                price = st.number_input("促销价 (元)", value=float(data['price']), step=0.01, min_value=0.0)
            with col2:
                original_price = st.number_input("原价 (元)", value=float(data['original_price']), step=0.01, min_value=0.0)

            col1, col2 = st.columns(2)
            with col1:
                stock_status = st.selectbox(
                    "库存状态",
                    ["有货", "库存紧张", "缺货", "预售"],
                    index=["有货", "库存紧张", "缺货", "预售"].index(data['stock_status'])
                )
            with col2:
                stock_count = st.number_input("库存数量", value=int(data['stock_count']), step=1, min_value=0)

            promo_text = st.text_input("促销文案", value=data['promo_text'])

            col1, col2 = st.columns(2)
            with col1:
                sales_volume = st.number_input("销量", value=int(data['sales_volume']), step=1, min_value=0)
            with col2:
                review_count = st.number_input("评论数", value=int(data['review_count']), step=1, min_value=0)

            rating = st.slider("评分", min_value=0.0, max_value=5.0, value=float(data['rating']), step=0.1)

            description = st.text_area("商品描述", value=data['description'], height=100)

            col1, col2 = st.columns(2)
            with col1:
                submit = st.form_submit_button("💾 更新商品信息", use_container_width=True, type="primary")
            with col2:
                reset = st.form_submit_button("🔄 恢复默认", use_container_width=True)

            if submit:
                new_data = {
                    'product_name': product_name,
                    'price': price,
                    'original_price': original_price,
                    'stock_status': stock_status,
                    'stock_count': stock_count,
                    'promo_text': promo_text,
                    'sales_volume': sales_volume,
                    'review_count': review_count,
                    'rating': rating,
                    'description': description,
                    'last_updated': datetime.now().isoformat()
                }
                save_data(new_data)
                st.session_state.data = new_data
                st.success("✅ 商品信息已更新！")
                st.rerun()

            if reset:
                save_data(DEFAULT_DATA)
                st.session_state.data = DEFAULT_DATA
                st.success("✅ 已恢复默认数据！")
                st.rerun()

    # ========== Tab 2: 快速场景 ==========
    with tab2:
        st.subheader("一键应用场景")
        st.caption("快速模拟常见业务场景")

        scenarios = [
            '💰 降价促销',
            '📦 库存告急',
            '🔥 爆款热卖',
            '🎉 新促销活动',
            '⬆️ 涨价',
            '❌ 缺货',
            '🆕 预售'
        ]

        for scenario in scenarios:
            if st.button(scenario, use_container_width=True):
                apply_scenario(scenario)

# ========== 底部说明 ==========
st.markdown("---")
st.info("""
**💡 使用说明**

1. **左侧** - 模拟真实的电商商品页面，显示当前商品信息
2. **右侧** - 动态控制面板，可以修改商品数据
3. **手动修改** - 精确控制每个字段
4. **快速场景** - 一键应用常见业务场景

**🔄 与监控系统联动**

1. 在此页面修改商品信息（价格、库存等）
2. 打开监控系统 Streamlit 界面 (`streamlit run streamlit_app.py`)
3. 在"竞品管理"中确保竞品URL指向此页面的服务器地址
4. 在"数据仪表板"点击"立即执行监控"
5. 监控系统将检测到变化并生成分析报告

**🌐 服务器地址**

如果监控系统和此页面在同一台电脑：
- URL: `http://localhost:8501` (此页面运行的端口)
- 需要在不同端口运行两个 Streamlit 应用

建议端口分配：
- 监控系统: `streamlit run streamlit_app.py --server.port 8502`
- 竞品页面: `streamlit run mock_competitor_streamlit.py --server.port 8501`
""")

# ========== 侧边栏：当前数据概览 ==========
with st.sidebar:
    st.header("📊 当前数据概览")

    st.json({
        "product_name": data['product_name'],
        "price": data['price'],
        "stock_status": data['stock_status'],
        "stock_count": data['stock_count'],
        "promo_text": data['promo_text'],
        "sales_volume": data['sales_volume'],
        "review_count": data['review_count'],
        "rating": data['rating']
    })

    st.markdown("---")

    st.caption(f"**页面地址**: http://localhost:8501")
    st.caption(f"**数据文件**: {DATA_FILE}")
    st.caption(f"**最后更新**: {data['last_updated']}")

    st.markdown("---")

    if st.button("📋 复制页面HTML", use_container_width=True):
        st.info("功能待实现：将当前页面导出为纯HTML")
