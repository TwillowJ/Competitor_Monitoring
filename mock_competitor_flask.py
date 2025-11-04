"""简单的竞品模拟页面 - Flask 版本（返回纯 HTML）"""

from flask import Flask, request, jsonify, render_template_string
import json
from pathlib import Path
from datetime import datetime

app = Flask(__name__)

# 数据文件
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
    """加载数据"""
    if DATA_FILE.exists():
        with open(DATA_FILE, 'r', encoding='utf-8') as f:
            return json.load(f)
    else:
        DATA_FILE.parent.mkdir(parents=True, exist_ok=True)
        save_data(DEFAULT_DATA)
        return DEFAULT_DATA


def save_data(data):
    """保存数据"""
    data['last_updated'] = datetime.now().isoformat()
    with open(DATA_FILE, 'w', encoding='utf-8') as f:
        json.dump(data, f, ensure_ascii=False, indent=2)


# HTML 模板（包含完整的商品信息，易于 LLM 提取）
HTML_TEMPLATE = """
<!DOCTYPE html>
<html lang="zh-CN">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>{{ data.product_name }} - 竞品A旗舰店</title>
    <style>
        body {
            font-family: -apple-system, BlinkMacSystemFont, 'Segoe UI', sans-serif;
            max-width: 1200px;
            margin: 0 auto;
            padding: 20px;
            background: #f5f5f5;
        }
        .container {
            background: white;
            padding: 30px;
            border-radius: 12px;
            box-shadow: 0 2px 10px rgba(0,0,0,0.1);
        }
        .header {
            background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
            color: white;
            padding: 20px;
            margin: -30px -30px 30px -30px;
            border-radius: 12px 12px 0 0;
        }
        .product-title {
            font-size: 28px;
            font-weight: bold;
            margin-bottom: 20px;
        }
        .price-section {
            background: #fff3cd;
            padding: 20px;
            border-radius: 8px;
            margin: 20px 0;
        }
        .current-price {
            color: #ff4757;
            font-size: 48px;
            font-weight: bold;
        }
        .original-price {
            color: #999;
            font-size: 24px;
            text-decoration: line-through;
            margin-left: 10px;
        }
        .info-grid {
            display: grid;
            grid-template-columns: repeat(3, 1fr);
            gap: 20px;
            margin: 20px 0;
        }
        .info-box {
            background: #f8f9fa;
            padding: 15px;
            border-radius: 8px;
        }
        .info-label {
            color: #666;
            font-size: 14px;
            margin-bottom: 5px;
        }
        .info-value {
            font-size: 20px;
            font-weight: bold;
            color: #333;
        }
        .promo-banner {
            background: #ff4757;
            color: white;
            padding: 15px;
            border-radius: 8px;
            font-size: 18px;
            text-align: center;
            margin: 20px 0;
        }
        .description {
            line-height: 1.8;
            color: #666;
            margin: 20px 0;
        }
        .control-panel {
            background: #e3f2fd;
            padding: 20px;
            border-radius: 8px;
            margin-top: 30px;
        }
        .btn {
            padding: 10px 20px;
            border: none;
            border-radius: 6px;
            cursor: pointer;
            font-size: 14px;
            margin: 5px;
        }
        .btn-primary {
            background: #667eea;
            color: white;
        }
        .form-group {
            margin: 10px 0;
        }
        .form-input {
            padding: 8px;
            border: 1px solid #ddd;
            border-radius: 4px;
            width: 200px;
        }
    </style>
</head>
<body>
    <div class="container">
        <div class="header">
            <h1>🏪 竞品A旗舰店</h1>
            <p>官方授权店铺，正品保证</p>
        </div>

        <!-- 商品标题 -->
        <div class="product-title">{{ data.product_name }}</div>

        <!-- 价格区域 -->
        <div class="price-section">
            <div>
                <span style="font-size: 18px; color: #666;">促销价：</span>
                <span class="current-price">¥{{ data.price }}</span>
                <span class="original-price">¥{{ data.original_price }}</span>
            </div>
        </div>

        <!-- 促销横幅 -->
        {% if data.promo_text %}
        <div class="promo-banner">
            🎉 {{ data.promo_text }}
        </div>
        {% endif %}

        <!-- 商品信息网格 -->
        <div class="info-grid">
            <div class="info-box">
                <div class="info-label">库存状态</div>
                <div class="info-value">{{ data.stock_status }}</div>
            </div>
            <div class="info-box">
                <div class="info-label">库存数量</div>
                <div class="info-value">{{ data.stock_count }} 件</div>
            </div>
            <div class="info-box">
                <div class="info-label">已售</div>
                <div class="info-value">{{ data.sales_volume }} 件</div>
            </div>
            <div class="info-box">
                <div class="info-label">评价数</div>
                <div class="info-value">{{ data.review_count }} 条</div>
            </div>
            <div class="info-box">
                <div class="info-label">综合评分</div>
                <div class="info-value">⭐ {{ data.rating }} 分</div>
            </div>
        </div>

        <!-- 商品描述 -->
        <div class="description">
            <strong>商品描述：</strong><br>
            {{ data.description }}
        </div>

        <!-- 控制面板 -->
        <div class="control-panel">
            <h3>⚙️ 动态控制面板（修改商品信息）</h3>
            <form method="POST" action="/update">
                <div class="form-group">
                    <label>价格：</label>
                    <input type="number" name="price" value="{{ data.price }}" step="0.01" class="form-input">
                </div>
                <div class="form-group">
                    <label>库存状态：</label>
                    <select name="stock_status" class="form-input">
                        <option value="有货" {% if data.stock_status == "有货" %}selected{% endif %}>有货</option>
                        <option value="库存紧张" {% if data.stock_status == "库存紧张" %}selected{% endif %}>库存紧张</option>
                        <option value="缺货" {% if data.stock_status == "缺货" %}selected{% endif %}>缺货</option>
                        <option value="预售" {% if data.stock_status == "预售" %}selected{% endif %}>预售</option>
                    </select>
                </div>
                <div class="form-group">
                    <label>促销文案：</label>
                    <input type="text" name="promo_text" value="{{ data.promo_text }}" class="form-input" style="width: 400px;">
                </div>
                <div class="form-group">
                    <label>库存数量：</label>
                    <input type="number" name="stock_count" value="{{ data.stock_count }}" class="form-input">
                </div>
                <div class="form-group">
                    <label>销量：</label>
                    <input type="number" name="sales_volume" value="{{ data.sales_volume }}" class="form-input">
                </div>
                <div class="form-group">
                    <label>评论数：</label>
                    <input type="number" name="review_count" value="{{ data.review_count }}" class="form-input">
                </div>
                <div class="form-group">
                    <label>评分：</label>
                    <input type="number" name="rating" value="{{ data.rating }}" step="0.1" min="0" max="5" class="form-input">
                </div>
                <button type="submit" class="btn btn-primary">💾 更新商品信息</button>
                <button type="button" onclick="applyScenario('降价')" class="btn">💰 降价促销</button>
                <button type="button" onclick="applyScenario('缺货')" class="btn">📦 库存告急</button>
            </form>
        </div>

        <p style="text-align: center; color: #999; margin-top: 30px;">
            最后更新: {{ data.last_updated }}
        </p>
    </div>

    <script>
        function applyScenario(scenario) {
            fetch('/scenario', {
                method: 'POST',
                headers: {'Content-Type': 'application/json'},
                body: JSON.stringify({scenario: scenario})
            }).then(() => location.reload());
        }
    </script>
</body>
</html>
"""


@app.route('/')
def index():
    """商品页面"""
    data = load_data()
    return render_template_string(HTML_TEMPLATE, data=data)


@app.route('/update', methods=['POST'])
def update():
    """更新商品信息"""
    data = load_data()

    # 更新字段
    data['price'] = float(request.form.get('price', data['price']))
    data['stock_status'] = request.form.get('stock_status', data['stock_status'])
    data['promo_text'] = request.form.get('promo_text', data['promo_text'])
    data['stock_count'] = int(request.form.get('stock_count', data['stock_count']))
    data['sales_volume'] = int(request.form.get('sales_volume', data['sales_volume']))
    data['review_count'] = int(request.form.get('review_count', data['review_count']))
    data['rating'] = float(request.form.get('rating', data['rating']))

    save_data(data)
    return render_template_string(HTML_TEMPLATE, data=data)


@app.route('/scenario', methods=['POST'])
def scenario():
    """应用快速场景"""
    data = load_data()
    scenario = request.json.get('scenario')

    if scenario == '降价':
        data['price'] = 79.9
        data['promo_text'] = '限时大促！满200减50，满300减80'
    elif scenario == '缺货':
        data['stock_status'] = '库存紧张'
        data['stock_count'] = 58

    save_data(data)
    return jsonify({"success": True})


if __name__ == '__main__':
    print("="*60)
    print("🏪 竞品模拟页面 (Flask - 纯 HTML)")
    print("="*60)
    print("访问地址: http://localhost:8501")
    print()
    print("功能:")
    print("1. 返回纯 HTML（LLM 可以提取）")
    print("2. 可以在页面上直接修改商品信息")
    print("3. 提供快速场景按钮")
    print()
    print("配置监控系统:")
    print("在竞品管理中，竞品URL设置为: http://localhost:8501")
    print("="*60)

    app.run(host='0.0.0.0', port=8501, debug=True)
