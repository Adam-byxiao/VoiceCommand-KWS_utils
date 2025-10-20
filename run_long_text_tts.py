#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
长句TTS播放器启动脚本
==================

启动基于wxPython的长句TTS播放器窗口应用
"""

import sys
import os
from pathlib import Path

# 添加项目根目录到Python路径
project_root = Path(__file__).parent
sys.path.insert(0, str(project_root))

# 设置工作目录
os.chdir(project_root)

if __name__ == "__main__":
    try:
        from app.long_text_tts_player import main
        main()
    except ImportError as e:
        print(f"导入错误: {e}")
        print("请确保已安装所需依赖：")
        print("pip install wxpython pygame")
        sys.exit(1)
    except Exception as e:
        print(f"启动失败: {e}")
        sys.exit(1)