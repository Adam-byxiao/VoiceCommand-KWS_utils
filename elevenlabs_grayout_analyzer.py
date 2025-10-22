#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
ElevenLabs置灰问题分析器
专门分析用户更新版本后仍然遇到ElevenLabs选项置灰的问题
"""

import os
import sys
import json
import subprocess
import importlib.util
from pathlib import Path

def print_header(title):
    """打印标题"""
    print(f"\n{'='*80}")
    print(f" {title}")
    print(f"{'='*80}")

def check_multiple_python_environments():
    """检查是否存在多个Python环境"""
    print_header("多Python环境检查")
    
    # 检查当前Python
    print(f"当前Python: {sys.executable}")
    print(f"当前版本: {sys.version}")
    
    # 检查PATH中的Python
    try:
        result = subprocess.run(['where', 'python'], capture_output=True, text=True, shell=True)
        if result.returncode == 0:
            python_paths = result.stdout.strip().split('\n')
            print(f"\nPATH中的Python:")
            for i, path in enumerate(python_paths, 1):
                print(f"  {i}. {path}")
        
        # 检查pip
        result = subprocess.run(['where', 'pip'], capture_output=True, text=True, shell=True)
        if result.returncode == 0:
            pip_paths = result.stdout.strip().split('\n')
            print(f"\nPATH中的pip:")
            for i, path in enumerate(pip_paths, 1):
                print(f"  {i}. {path}")
                
    except Exception as e:
        print(f"检查PATH失败: {e}")

def check_virtual_environments():
    """检查虚拟环境"""
    print_header("虚拟环境检查")
    
    # 检查是否在虚拟环境中
    if hasattr(sys, 'real_prefix') or (hasattr(sys, 'base_prefix') and sys.base_prefix != sys.prefix):
        print(f"✓ 当前在虚拟环境中")
        print(f"  虚拟环境路径: {sys.prefix}")
        print(f"  基础Python路径: {getattr(sys, 'base_prefix', sys.prefix)}")
    else:
        print(f"✗ 当前不在虚拟环境中")
    
    # 检查常见虚拟环境
    venv_indicators = [
        'VIRTUAL_ENV',
        'CONDA_DEFAULT_ENV',
        'PIPENV_ACTIVE'
    ]
    
    print(f"\n环境变量检查:")
    for var in venv_indicators:
        value = os.environ.get(var)
        if value:
            print(f"  ✓ {var}: {value}")
        else:
            print(f"  ✗ {var}: 未设置")

def check_elevenlabs_installation_locations():
    """检查ElevenLabs库的安装位置"""
    print_header("ElevenLabs库安装位置检查")
    
    try:
        import elevenlabs
        print(f"✓ 当前导入的ElevenLabs库:")
        print(f"  路径: {elevenlabs.__file__}")
        print(f"  版本: {getattr(elevenlabs, '__version__', '未知')}")
    except ImportError:
        print(f"✗ 无法导入ElevenLabs库")
    
    # 使用pip show检查安装信息
    try:
        result = subprocess.run([sys.executable, '-m', 'pip', 'show', 'elevenlabs'], 
                              capture_output=True, text=True)
        if result.returncode == 0:
            print(f"\npip show elevenlabs:")
            print(result.stdout)
        else:
            print(f"\npip show失败: {result.stderr}")
    except Exception as e:
        print(f"pip show执行失败: {e}")
    
    # 检查site-packages中的elevenlabs
    for path in sys.path:
        elevenlabs_path = os.path.join(path, 'elevenlabs')
        if os.path.exists(elevenlabs_path):
            print(f"\n发现ElevenLabs库: {elevenlabs_path}")
            # 检查版本文件
            version_files = ['__init__.py', '_version.py', 'version.py']
            for vf in version_files:
                vf_path = os.path.join(elevenlabs_path, vf)
                if os.path.exists(vf_path):
                    try:
                        with open(vf_path, 'r', encoding='utf-8') as f:
                            content = f.read()
                            if '__version__' in content:
                                print(f"  版本信息在: {vf}")
                                # 提取版本号
                                for line in content.split('\n'):
                                    if '__version__' in line and '=' in line:
                                        print(f"    {line.strip()}")
                                        break
                    except Exception as e:
                        print(f"  读取{vf}失败: {e}")

def check_import_path_conflicts():
    """检查导入路径冲突"""
    print_header("导入路径冲突检查")
    
    print(f"Python路径 (sys.path):")
    for i, path in enumerate(sys.path):
        print(f"  {i}: {path}")
        
        # 检查是否有elevenlabs相关文件
        if os.path.exists(path):
            elevenlabs_items = []
            try:
                for item in os.listdir(path):
                    if 'elevenlabs' in item.lower():
                        elevenlabs_items.append(item)
                if elevenlabs_items:
                    print(f"    ElevenLabs相关项目: {elevenlabs_items}")
            except PermissionError:
                print(f"    (无权限访问)")
            except Exception as e:
                print(f"    (访问失败: {e})")

def check_cache_issues():
    """检查缓存问题"""
    print_header("Python缓存检查")
    
    # 检查__pycache__文件夹
    app_dir = os.path.join(os.getcwd(), 'app')
    if os.path.exists(app_dir):
        pycache_dirs = []
        for root, dirs, files in os.walk(app_dir):
            if '__pycache__' in dirs:
                pycache_dirs.append(os.path.join(root, '__pycache__'))
        
        if pycache_dirs:
            print(f"发现__pycache__目录:")
            for cache_dir in pycache_dirs:
                print(f"  {cache_dir}")
                try:
                    cache_files = os.listdir(cache_dir)
                    elevenlabs_cache = [f for f in cache_files if 'elevenlabs' in f]
                    if elevenlabs_cache:
                        print(f"    ElevenLabs缓存文件: {elevenlabs_cache}")
                except Exception as e:
                    print(f"    读取失败: {e}")
        else:
            print(f"未发现__pycache__目录")
    
    # 检查.pyc文件
    pyc_files = []
    if os.path.exists(app_dir):
        for root, dirs, files in os.walk(app_dir):
            for file in files:
                if file.endswith('.pyc') and 'elevenlabs' in file:
                    pyc_files.append(os.path.join(root, file))
    
    if pyc_files:
        print(f"\n发现ElevenLabs相关.pyc文件:")
        for pyc_file in pyc_files:
            print(f"  {pyc_file}")
    else:
        print(f"\n未发现ElevenLabs相关.pyc文件")

def check_file_permissions():
    """检查文件权限"""
    print_header("文件权限检查")
    
    files_to_check = [
        'app/elevenlabs_tts_service.py',
        'app/long_text_tts_player.py'
    ]
    
    for file_path in files_to_check:
        if os.path.exists(file_path):
            try:
                # 检查读权限
                with open(file_path, 'r') as f:
                    f.read(1)
                print(f"✓ {file_path}: 可读")
                
                # 检查文件状态
                stat = os.stat(file_path)
                print(f"  大小: {stat.st_size} 字节")
                print(f"  修改时间: {stat.st_mtime}")
                
            except PermissionError:
                print(f"✗ {file_path}: 权限不足")
            except Exception as e:
                print(f"✗ {file_path}: 访问失败 - {e}")
        else:
            print(f"✗ {file_path}: 文件不存在")

def check_requirements_consistency():
    """检查requirements.txt一致性"""
    print_header("依赖一致性检查")
    
    req_files = ['requirements.txt', 'app/requirements.txt']
    
    for req_file in req_files:
        if os.path.exists(req_file):
            print(f"\n检查 {req_file}:")
            try:
                with open(req_file, 'r', encoding='utf-8') as f:
                    content = f.read()
                
                lines = content.strip().split('\n')
                for line in lines:
                    if 'elevenlabs' in line.lower():
                        print(f"  ElevenLabs依赖: {line}")
                        
                        # 检查是否安装了对应版本
                        try:
                            result = subprocess.run([sys.executable, '-m', 'pip', 'list'], 
                                                  capture_output=True, text=True)
                            if result.returncode == 0:
                                for installed_line in result.stdout.split('\n'):
                                    if installed_line.startswith('elevenlabs'):
                                        print(f"  已安装版本: {installed_line}")
                                        break
                        except Exception as e:
                            print(f"  检查已安装版本失败: {e}")
                            
            except Exception as e:
                print(f"  读取失败: {e}")
        else:
            print(f"\n{req_file}: 不存在")

def simulate_user_scenario():
    """模拟用户场景"""
    print_header("用户场景模拟")
    
    print("模拟用户更新后的导入过程...")
    
    # 清理导入缓存
    modules_to_remove = []
    for module_name in sys.modules:
        if 'elevenlabs' in module_name:
            modules_to_remove.append(module_name)
    
    print(f"清理已导入的ElevenLabs模块: {modules_to_remove}")
    for module_name in modules_to_remove:
        del sys.modules[module_name]
    
    # 重新导入
    try:
        import elevenlabs
        print(f"✓ 重新导入ElevenLabs成功")
        
        # 模拟long_text_tts_player的导入
        current_dir = os.getcwd()
        app_dir = os.path.join(current_dir, 'app')
        
        if app_dir not in sys.path:
            sys.path.insert(0, app_dir)
        
        try:
            import elevenlabs_tts_service
            print(f"✓ elevenlabs_tts_service导入成功")
            
            from elevenlabs_tts_service import ElevenLabsTTSService
            print(f"✓ ElevenLabsTTSService导入成功")
            
            # 模拟ELEVENLABS_AVAILABLE设置
            ELEVENLABS_AVAILABLE = True
            print(f"✓ ELEVENLABS_AVAILABLE = {ELEVENLABS_AVAILABLE}")
            
        except Exception as e:
            print(f"✗ elevenlabs_tts_service导入失败: {e}")
            ELEVENLABS_AVAILABLE = False
            print(f"✗ ELEVENLABS_AVAILABLE = {ELEVENLABS_AVAILABLE}")
            
    except Exception as e:
        print(f"✗ 重新导入ElevenLabs失败: {e}")

def provide_comprehensive_solutions():
    """提供全面的解决方案"""
    print_header("全面解决方案")
    
    solutions = [
        "=== 基础解决方案 ===",
        "1. 确认Python环境:",
        "   - 确保使用正确的Python解释器",
        "   - 如果使用虚拟环境，确保已激活",
        "   - 检查 'where python' 和 'where pip' 的输出",
        "",
        "2. 重新安装ElevenLabs库:",
        "   pip uninstall elevenlabs",
        "   pip install elevenlabs",
        "",
        "3. 清理Python缓存:",
        "   - 删除app/__pycache__文件夹",
        "   - 删除所有.pyc文件",
        "",
        "=== 高级解决方案 ===",
        "4. 检查导入路径:",
        "   - 确保app目录在Python路径中",
        "   - 检查是否有路径冲突",
        "",
        "5. 验证文件完整性:",
        "   - 确保elevenlabs_tts_service.py文件完整",
        "   - 检查文件权限",
        "",
        "6. 环境隔离:",
        "   - 创建新的虚拟环境",
        "   - 在新环境中重新安装依赖",
        "",
        "=== 调试步骤 ===",
        "7. 逐步调试:",
        "   - 在Python REPL中手动导入模块",
        "   - 检查具体的错误信息",
        "   - 使用 'python -v' 查看详细导入过程",
        "",
        "8. 检查依赖冲突:",
        "   - 运行 'pip check' 检查依赖冲突",
        "   - 更新相关依赖库",
        "",
        "=== 最终方案 ===",
        "9. 完全重置:",
        "   - 卸载所有相关库",
        "   - 清理所有缓存",
        "   - 重新安装所有依赖",
        "",
        "10. 联系支持:",
        "    - 提供详细的错误日志",
        "    - 包含环境信息和诊断结果"
    ]
    
    for solution in solutions:
        print(solution)

def main():
    """主函数"""
    print("ElevenLabs置灰问题深度分析器")
    print("专门分析用户更新版本后仍然遇到置灰的问题")
    
    check_multiple_python_environments()
    check_virtual_environments()
    check_elevenlabs_installation_locations()
    check_import_path_conflicts()
    check_cache_issues()
    check_file_permissions()
    check_requirements_consistency()
    simulate_user_scenario()
    provide_comprehensive_solutions()
    
    print_header("分析完成")
    print("如果问题仍然存在，请按照上述解决方案逐步排查。")

if __name__ == "__main__":
    main()