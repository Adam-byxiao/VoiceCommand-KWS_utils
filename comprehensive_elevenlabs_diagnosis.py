#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
ElevenLabs TTS 全面诊断工具
用于诊断ElevenLabs选项置灰的所有可能原因
"""

import os
import sys
import importlib
import traceback
from pathlib import Path

def print_section(title):
    """打印分节标题"""
    print(f"\n{'='*60}")
    print(f" {title}")
    print(f"{'='*60}")

def check_python_environment():
    """检查Python环境"""
    print_section("Python环境检查")
    print(f"Python版本: {sys.version}")
    print(f"Python路径: {sys.executable}")
    print(f"当前工作目录: {os.getcwd()}")
    print(f"Python路径列表:")
    for i, path in enumerate(sys.path):
        print(f"  {i}: {path}")

def check_elevenlabs_installation():
    """检查ElevenLabs库安装情况"""
    print_section("ElevenLabs库安装检查")
    
    try:
        import elevenlabs
        print(f"✓ ElevenLabs库已安装")
        print(f"  版本: {getattr(elevenlabs, '__version__', '未知')}")
        print(f"  安装路径: {elevenlabs.__file__}")
        
        # 检查可用的模块和函数
        print(f"\n可用的模块和函数:")
        attrs = dir(elevenlabs)
        for attr in sorted(attrs):
            if not attr.startswith('_'):
                obj = getattr(elevenlabs, attr)
                obj_type = type(obj).__name__
                print(f"  - {attr} ({obj_type})")
        
        # 检查特定的API
        print(f"\n关键API检查:")
        
        # 检查ElevenLabs客户端类
        try:
            from elevenlabs import ElevenLabs
            print(f"  ✓ ElevenLabs客户端类可用")
        except ImportError as e:
            print(f"  ✗ ElevenLabs客户端类不可用: {e}")
        
        # 检查旧版generate函数
        try:
            from elevenlabs import generate
            print(f"  ✓ generate函数可用 (旧版API)")
        except ImportError as e:
            print(f"  ✗ generate函数不可用: {e}")
        
        # 检查新版API
        try:
            client = elevenlabs.ElevenLabs(api_key="test")
            if hasattr(client, 'text_to_speech'):
                print(f"  ✓ text_to_speech模块可用 (新版API)")
                if hasattr(client.text_to_speech, 'convert'):
                    print(f"  ✓ text_to_speech.convert方法可用")
                else:
                    print(f"  ✗ text_to_speech.convert方法不可用")
            else:
                print(f"  ✗ text_to_speech模块不可用")
        except Exception as e:
            print(f"  ✗ 新版API检查失败: {e}")
            
    except ImportError as e:
        print(f"✗ ElevenLabs库未安装或导入失败: {e}")
        return False
    
    return True

def check_elevenlabs_service_file():
    """检查elevenlabs_tts_service.py文件"""
    print_section("elevenlabs_tts_service.py文件检查")
    
    # 查找文件
    possible_paths = [
        "elevenlabs_tts_service.py",
        "app/elevenlabs_tts_service.py",
        os.path.join(os.getcwd(), "elevenlabs_tts_service.py"),
        os.path.join(os.getcwd(), "app", "elevenlabs_tts_service.py")
    ]
    
    service_file = None
    for path in possible_paths:
        if os.path.exists(path):
            service_file = path
            break
    
    if not service_file:
        print(f"✗ elevenlabs_tts_service.py文件未找到")
        print(f"  搜索路径:")
        for path in possible_paths:
            print(f"    - {path}")
        return False
    
    print(f"✓ 找到文件: {service_file}")
    
    # 检查文件内容
    try:
        with open(service_file, 'r', encoding='utf-8') as f:
            content = f.read()
        
        print(f"  文件大小: {len(content)} 字符")
        
        # 检查导入语句
        print(f"\n导入语句检查:")
        lines = content.split('\n')
        for i, line in enumerate(lines[:20], 1):  # 只检查前20行
            if 'import' in line and ('elevenlabs' in line or 'generate' in line):
                print(f"  第{i}行: {line.strip()}")
        
        # 检查是否包含旧版API
        if 'from elevenlabs import generate' in content:
            print(f"  ⚠️  发现旧版generate函数导入")
        
        if 'generate(' in content:
            print(f"  ⚠️  发现generate函数调用")
        
        # 检查是否包含新版API
        if 'text_to_speech.convert' in content:
            print(f"  ✓ 发现新版API调用")
        
        return True
        
    except Exception as e:
        print(f"✗ 读取文件失败: {e}")
        return False

def test_elevenlabs_service_import():
    """测试elevenlabs_tts_service模块导入"""
    print_section("elevenlabs_tts_service模块导入测试")
    
    # 确保当前目录在Python路径中
    current_dir = os.getcwd()
    app_dir = os.path.join(current_dir, 'app')
    
    if current_dir not in sys.path:
        sys.path.insert(0, current_dir)
        print(f"添加到Python路径: {current_dir}")
    
    if os.path.exists(app_dir) and app_dir not in sys.path:
        sys.path.insert(0, app_dir)
        print(f"添加到Python路径: {app_dir}")
    
    try:
        # 尝试导入模块
        import elevenlabs_tts_service
        print(f"✓ elevenlabs_tts_service模块导入成功")
        print(f"  模块路径: {elevenlabs_tts_service.__file__}")
        
        # 检查ElevenLabsTTSService类
        if hasattr(elevenlabs_tts_service, 'ElevenLabsTTSService'):
            print(f"✓ ElevenLabsTTSService类可用")
            
            # 尝试实例化
            try:
                service = elevenlabs_tts_service.ElevenLabsTTSService(api_key="test_key")
                print(f"✓ ElevenLabsTTSService实例化成功")
                
                # 检查关键方法
                methods = ['get_available_voices', 'synthesize_text', 'synthesize_text_stream']
                for method in methods:
                    if hasattr(service, method):
                        print(f"  ✓ {method}方法可用")
                    else:
                        print(f"  ✗ {method}方法不可用")
                        
            except Exception as e:
                print(f"✗ ElevenLabsTTSService实例化失败: {e}")
                print(f"  错误详情: {traceback.format_exc()}")
        else:
            print(f"✗ ElevenLabsTTSService类不可用")
        
        return True
        
    except ImportError as e:
        print(f"✗ elevenlabs_tts_service模块导入失败: {e}")
        print(f"  错误详情: {traceback.format_exc()}")
        return False
    except Exception as e:
        print(f"✗ 模块导入过程中发生错误: {e}")
        print(f"  错误详情: {traceback.format_exc()}")
        return False

def simulate_long_text_tts_import():
    """模拟long_text_tts_player.py中的导入逻辑"""
    print_section("模拟long_text_tts_player.py导入逻辑")
    
    # 模拟原始导入逻辑
    ELEVENLABS_AVAILABLE = False
    
    try:
        from elevenlabs_tts_service import ElevenLabsTTSService
        ELEVENLABS_AVAILABLE = True
        print(f"✓ 模拟导入成功，ELEVENLABS_AVAILABLE = {ELEVENLABS_AVAILABLE}")
    except ImportError as e:
        ELEVENLABS_AVAILABLE = False
        print(f"✗ 模拟导入失败，ELEVENLABS_AVAILABLE = {ELEVENLABS_AVAILABLE}")
        print(f"  导入错误: {e}")
    
    return ELEVENLABS_AVAILABLE

def check_dependencies():
    """检查相关依赖"""
    print_section("相关依赖检查")
    
    dependencies = [
        'requests',
        'httpx',
        'pydantic',
        'typing_extensions'
    ]
    
    for dep in dependencies:
        try:
            module = importlib.import_module(dep)
            version = getattr(module, '__version__', '未知')
            print(f"✓ {dep}: {version}")
        except ImportError:
            print(f"✗ {dep}: 未安装")

def check_network_connectivity():
    """检查网络连接"""
    print_section("网络连接检查")
    
    try:
        import requests
        response = requests.get('https://api.elevenlabs.io', timeout=5)
        print(f"✓ ElevenLabs API可访问，状态码: {response.status_code}")
    except Exception as e:
        print(f"✗ ElevenLabs API不可访问: {e}")

def provide_solutions():
    """提供解决方案"""
    print_section("可能的解决方案")
    
    solutions = [
        "1. 重新安装ElevenLabs库:",
        "   pip uninstall elevenlabs",
        "   pip install elevenlabs",
        "",
        "2. 检查Python环境:",
        "   确保使用正确的Python环境和虚拟环境",
        "",
        "3. 检查文件路径:",
        "   确保elevenlabs_tts_service.py在正确的位置",
        "",
        "4. 清理Python缓存:",
        "   删除__pycache__文件夹",
        "   删除.pyc文件",
        "",
        "5. 检查代码兼容性:",
        "   确保elevenlabs_tts_service.py使用新版API",
        "",
        "6. 重启应用程序:",
        "   完全关闭并重新启动应用程序",
        "",
        "7. 检查防火墙和网络:",
        "   确保可以访问ElevenLabs API"
    ]
    
    for solution in solutions:
        print(solution)

def main():
    """主函数"""
    print("ElevenLabs TTS 全面诊断工具")
    print("=" * 60)
    
    # 执行所有检查
    check_python_environment()
    elevenlabs_installed = check_elevenlabs_installation()
    service_file_ok = check_elevenlabs_service_file()
    service_import_ok = test_elevenlabs_service_import()
    elevenlabs_available = simulate_long_text_tts_import()
    check_dependencies()
    
    if elevenlabs_installed:
        check_network_connectivity()
    
    # 总结
    print_section("诊断总结")
    print(f"ElevenLabs库安装: {'✓' if elevenlabs_installed else '✗'}")
    print(f"服务文件存在: {'✓' if service_file_ok else '✗'}")
    print(f"服务模块导入: {'✓' if service_import_ok else '✗'}")
    print(f"ELEVENLABS_AVAILABLE: {'✓' if elevenlabs_available else '✗'}")
    
    if not elevenlabs_available:
        print(f"\n⚠️  ElevenLabs选项将被置灰")
        provide_solutions()
    else:
        print(f"\n✓ ElevenLabs功能应该可以正常使用")

if __name__ == "__main__":
    main()