#!/usr/bin/env python3
"""启动 Web 界面服务器"""

import sys
from pathlib import Path

# 添加项目根目录到路径
project_root = Path(__file__).parent
sys.path.insert(0, str(project_root))

if __name__ == "__main__":
    # 加载环境变量
    try:
        from dotenv import load_dotenv
        load_dotenv()
    except ImportError:
        pass

    import uvicorn
    import logging

    # 设置日志
    logging.basicConfig(
        level=logging.INFO,
        format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
    )

    print("="*60)
    print("🚀 电商竞品监控系统 Web 界面")
    print("="*60)
    print()
    print("前端界面: http://localhost:8080")
    print("API 文档: http://localhost:8080/docs")
    print()
    print("按 Ctrl+C 停止服务器")
    print("="*60)
    print()

    # 启动服务器
    uvicorn.run(
        "src.api.server:app",
        host="0.0.0.0",
        port=8080,
        reload=True,
        log_level="info"
    )
