#!/usr/bin/env python3
"""
调试RIR路径问题的测试脚本
"""

import os
import sys
from pathlib import Path

# 添加项目路径
project_root = Path(__file__).parent
sys.path.insert(0, str(project_root))

def test_path_resolution():
    """测试路径解析"""
    print("=== RIR路径解析调试 ===")
    print(f"当前工作目录: {os.getcwd()}")
    print(f"项目根目录: {project_root}")
    
    # 测试不同的路径配置
    test_paths = [
        "data/rir",
        "../data/rir", 
        "D:/work/Repository/VoiceCommand-KWS_utils/data/rir",
        str(project_root / "data" / "rir")
    ]
    
    print("\n路径解析测试:")
    for path in test_paths:
        abs_path = os.path.abspath(path)
        exists = os.path.exists(abs_path)
        print(f"  输入路径: {path}")
        print(f"  绝对路径: {abs_path}")
        print(f"  是否存在: {'✓' if exists else '✗'}")
        print()

def test_from_app_directory():
    """从app目录测试路径解析"""
    print("=== 从app目录测试路径解析 ===")
    
    # 保存原始工作目录
    original_cwd = os.getcwd()
    app_dir = project_root / "app"
    
    try:
        # 切换到app目录
        os.chdir(app_dir)
        print(f"切换到app目录: {os.getcwd()}")
        
        # 测试路径解析
        test_paths = [
            "data/rir",
            "../data/rir",
            "D:/work/Repository/VoiceCommand-KWS_utils/data/rir"
        ]
        
        print("\n从app目录的路径解析:")
        for path in test_paths:
            abs_path = os.path.abspath(path)
            exists = os.path.exists(abs_path)
            print(f"  输入路径: {path}")
            print(f"  绝对路径: {abs_path}")
            print(f"  是否存在: {'✓' if exists else '✗'}")
            print()
            
    finally:
        # 恢复原始工作目录
        os.chdir(original_cwd)

def test_rir_config():
    """测试RIRConfig的路径处理"""
    print("=== 测试RIRConfig路径处理 ===")
    
    try:
        from kws_utils.data_generator.rir_processor import RIRConfig
        
        # 测试不同路径配置
        test_configs = [
            ("data/rir", "相对路径(错误)"),
            ("../data/rir", "相对路径(正确)"),
            ("D:/work/Repository/VoiceCommand-KWS_utils/data/rir", "绝对路径")
        ]
        
        for path, description in test_configs:
            print(f"\n测试 {description}: {path}")
            config = RIRConfig(rir_dir=path)
            print(f"  配置后的路径: {config.rir_dir}")
            print(f"  路径是否存在: {'✓' if os.path.exists(config.rir_dir) else '✗'}")
            
    except Exception as e:
        print(f"RIRConfig测试失败: {e}")

def test_from_app_with_rir_config():
    """从app目录测试RIRConfig"""
    print("=== 从app目录测试RIRConfig ===")
    
    original_cwd = os.getcwd()
    app_dir = project_root / "app"
    
    try:
        os.chdir(app_dir)
        print(f"当前工作目录: {os.getcwd()}")
        
        from kws_utils.data_generator.rir_processor import RIRConfig
        
        # 测试GUI中使用的路径
        config = RIRConfig(rir_dir="../data/rir")
        print(f"GUI配置路径: ../data/rir")
        print(f"解析后路径: {config.rir_dir}")
        print(f"路径是否存在: {'✓' if os.path.exists(config.rir_dir) else '✗'}")
        
        # 检查RIR子目录
        if os.path.exists(config.rir_dir):
            for room_size in ["small", "medium", "large"]:
                room_dir = os.path.join(config.rir_dir, f"{room_size}room")
                exists = os.path.exists(room_dir)
                print(f"  {room_size}room目录: {'✓' if exists else '✗'}")
        
    except Exception as e:
        print(f"从app目录测试RIRConfig失败: {e}")
    finally:
        os.chdir(original_cwd)

def main():
    """主函数"""
    test_path_resolution()
    test_from_app_directory()
    test_rir_config()
    test_from_app_with_rir_config()

if __name__ == "__main__":
    main()