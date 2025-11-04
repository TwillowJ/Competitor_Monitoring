"""Mock 电商商品页面服务器 - 用于 MVP 测试

这个简单的 HTTP 服务器模拟一个电商商品详情页，
包含价格、库存、促销等信息，用于测试监控系统。

运行方式: python mock_server.py
访问地址: http://localhost:8000
"""

from http.server import HTTPServer, BaseHTTPRequestHandler
import json
from datetime import datetime


class MockProductPageHandler(BaseHTTPRequestHandler):
    """模拟电商商品页面的请求处理器"""

    # 模拟商品数据（会随时间变化，模拟真实场景）
    MOCK_DATA = {
        "version": 2,  # 用于模拟页面变化
        "product_name": "三只松鼠每日坚果混合装30包",
        "price": 79.9,  # 降价了！从 89.9 降到 79.9
        "original_price": 129.9,
        "stock_status": "有货",
        "sales_volume": 16240,  # 销量增加
        "review_count": 3687,
        "rating": 4.8,
        "promo_text": "限时秒杀！双11大促，买2件送保温杯，前1000名送运费险",  # 促销升级
        "seller": "竞品A旗舰店"
    }

    def do_GET(self):
        """处理 GET 请求"""
        # 返回模拟的 HTML 商品页面
        self.send_response(200)
        self.send_header('Content-type', 'text/html; charset=utf-8')
        self.end_headers()

        html_content = self._generate_product_html()
        self.wfile.write(html_content.encode('utf-8'))

        print(f"[{datetime.now().strftime('%H:%M:%S')}] 页面访问 - 价格: ¥{self.MOCK_DATA['price']}")

    def _generate_product_html(self):
        """生成模拟的电商商品页面 HTML"""
        data = self.MOCK_DATA

        html = f'''
<!DOCTYPE html>
<html lang="zh-CN">
<head>
    <meta charset="UTF-8">
    <title>{data["product_name"]} - {data["seller"]}</title>
    <style>
        body {{ font-family: Arial, sans-serif; max-width: 1200px; margin: 0 auto; padding: 20px; }}
        .product-title {{ font-size: 24px; font-weight: bold; margin: 20px 0; }}
        .price-section {{ background: #f5f5f5; padding: 20px; border-radius: 5px; margin: 20px 0; }}
        .price {{ color: #e4393c; font-size: 32px; font-weight: bold; }}
        .original-price {{ color: #999; text-decoration: line-through; font-size: 16px; margin-left: 10px; }}
        .stock {{ color: #00b43c; font-size: 18px; margin: 10px 0; }}
        .promo {{ background: #fff4e6; padding: 15px; border-left: 4px solid #ff6700; margin: 20px 0; }}
        .stats {{ display: flex; gap: 30px; margin: 20px 0; }}
        .stat-item {{ display: flex; flex-direction: column; }}
        .stat-label {{ color: #666; font-size: 14px; }}
        .stat-value {{ font-size: 20px; font-weight: bold; color: #333; }}
        .seller {{ color: #666; margin: 10px 0; }}
        .timestamp {{ color: #999; font-size: 12px; margin-top: 30px; }}
    </style>
</head>
<body>
    <div class="seller">店铺: {data["seller"]}</div>

    <h1 class="product-title">{data["product_name"]}</h1>

    <div class="price-section">
        <div>
            促销价: <span class="price">¥{data["price"]}</span>
            <span class="original-price">¥{data["original_price"]}</span>
        </div>
        <div class="stock">库存状态: {data["stock_status"]}</div>
    </div>

    <div class="promo">
        <strong>🎉 促销活动:</strong> {data["promo_text"]}
    </div>

    <div class="stats">
        <div class="stat-item">
            <span class="stat-label">累计销量</span>
            <span class="stat-value">{data["sales_volume"]}+</span>
        </div>
        <div class="stat-item">
            <span class="stat-label">用户评价</span>
            <span class="stat-value">{data["review_count"]}</span>
        </div>
        <div class="stat-item">
            <span class="stat-label">综合评分</span>
            <span class="stat-value">{data["rating"]}</span>
        </div>
    </div>

    <div class="timestamp">
        页面生成时间: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}
    </div>

    <!-- 商品详情等其他内容... -->
    <div style="margin-top: 50px; padding: 20px; background: #f9f9f9; border-radius: 5px;">
        <h3>商品详情</h3>
        <p>本商品为 Mock 测试数据，用于演示电商竞品监控系统。</p>
        <p>包含完整的电商页面元素：价格、库存、促销、销量、评价等。</p>
    </div>
</body>
</html>
'''
        return html

    def log_message(self, format, *args):
        """禁用默认的访问日志（我们自己打印）"""
        pass


def run_mock_server(port=8000):
    """启动 Mock 服务器"""
    server_address = ('', port)
    httpd = HTTPServer(server_address, MockProductPageHandler)

    print("\n" + "="*70)
    print("🚀 Mock 电商商品页面服务器已启动")
    print("="*70)
    print(f"访问地址: http://localhost:{port}")
    print(f"商品名称: {MockProductPageHandler.MOCK_DATA['product_name']}")
    print(f"当前价格: ¥{MockProductPageHandler.MOCK_DATA['price']}")
    print("\n按 Ctrl+C 停止服务器")
    print("="*70 + "\n")

    try:
        httpd.serve_forever()
    except KeyboardInterrupt:
        print("\n\n服务器已停止")
        httpd.shutdown()


if __name__ == "__main__":
    run_mock_server()
