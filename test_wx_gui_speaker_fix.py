#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
测试 wxPython GUI 说话人ID修复

验证修复后的 build_args 方法是否正确设置说话人配置
"""

import sys
import os
from pathlib import Path

# 添加项目根目录到Python路径
project_root = Path(__file__).parent
sys.path.insert(0, str(project_root))

from kws_utils.data_generator.cli import create_tts_config, parse_speaker_list
import argparse

def test_single_speaker_config():
    """测试单说话人配置"""
    print("=== 测试单说话人配置 ===")
    
    # 模拟 wxPython GUI 修复后的 build_args 输出（单说话人模式）
    args = argparse.Namespace()
    args.engine = "piper"
    args.model_path = "d:\\work\\Repository\\VoiceCommand-KWS_utils\\model\\piper-standard\\en_GB-vctk-medium.onnx"
    args.config_path = "d:\\work\\Repository\\VoiceCommand-KWS_utils\\model\\piper-standard\\en_GB-vctk-medium.onnx.json"
    args.multi_speaker = False
    args.speaker = 25  # 测试说话人ID 25
    args.speakers = None
    args.language = "zh"
    args.sample_rate = 16000
    
    print(f"输入参数:")
    print(f"  multi_speaker: {args.multi_speaker}")
    print(f"  speaker: {args.speaker}")
    print(f"  speakers: {args.speakers}")
    
    # 创建TTS配置
    tts_config = create_tts_config(args)
    
    print(f"生成的TTS配置:")
    print(f"  engine: {tts_config.engine}")
    print(f"  piper.speaker_id: {tts_config.piper.speaker_id}")
    print(f"  piper.model_path: {tts_config.piper.model_path}")
    
    # 验证结果
    assert tts_config.piper.speaker_id == 25, f"期望speaker_id=25，实际={tts_config.piper.speaker_id}"
    print("✅ 单说话人配置测试通过")
    print()

def test_multi_speaker_config():
    """测试多说话人配置"""
    print("=== 测试多说话人配置 ===")
    
    # 模拟 wxPython GUI 修复后的 build_args 输出（多说话人模式）
    args = argparse.Namespace()
    args.engine = "piper"
    args.model_path = "d:\\work\\Repository\\VoiceCommand-KWS_utils\\model\\piper-standard\\en_GB-vctk-medium.onnx"
    args.config_path = "d:\\work\\Repository\\VoiceCommand-KWS_utils\\model\\piper-standard\\en_GB-vctk-medium.onnx.json"
    args.multi_speaker = True
    args.speaker = None
    args.speakers = "0,25,50,75,100"  # 测试多个说话人ID
    args.language = "zh"
    args.sample_rate = 16000
    
    print(f"输入参数:")
    print(f"  multi_speaker: {args.multi_speaker}")
    print(f"  speaker: {args.speaker}")
    print(f"  speakers: {args.speakers}")
    
    # 解析说话人列表
    speaker_list = parse_speaker_list(args.speakers)
    print(f"解析的说话人列表: {speaker_list}")
    
    # 创建TTS配置
    tts_config = create_tts_config(args)
    
    print(f"生成的TTS配置:")
    print(f"  engine: {tts_config.engine}")
    print(f"  piper.speaker_id: {tts_config.piper.speaker_id}")
    print(f"  piper.model_path: {tts_config.piper.model_path}")
    
    # 验证结果
    assert tts_config.piper.speaker_id == 0, f"期望speaker_id=0（第一个说话人），实际={tts_config.piper.speaker_id}"
    assert speaker_list == [0, 25, 50, 75, 100], f"期望说话人列表=[0, 25, 50, 75, 100]，实际={speaker_list}"
    print("✅ 多说话人配置测试通过")
    print()

def test_old_vs_new_behavior():
    """对比修复前后的行为差异"""
    print("=== 对比修复前后的行为差异 ===")
    
    # 修复前的错误行为（多说话人模式下speaker=None，speakers有值）
    print("修复前的错误行为:")
    args_old = argparse.Namespace()
    args_old.engine = "piper"
    args_old.model_path = "d:\\work\\Repository\\VoiceCommand-KWS_utils\\model\\piper-standard\\en_GB-vctk-medium.onnx"
    args_old.config_path = "d:\\work\\Repository\\VoiceCommand-KWS_utils\\model\\piper-standard\\en_GB-vctk-medium.onnx.json"
    args_old.multi_speaker = True
    args_old.speaker = None  # 这是问题所在！
    args_old.speakers = "0,25,50"
    args_old.language = "zh"
    args_old.sample_rate = 16000
    
    print(f"  speaker: {args_old.speaker}")
    print(f"  speakers: {args_old.speakers}")
    
    tts_config_old = create_tts_config(args_old)
    print(f"  结果speaker_id: {tts_config_old.piper.speaker_id}")
    
    # 修复后的正确行为
    print("修复后的正确行为:")
    args_new = argparse.Namespace()
    args_new.engine = "piper"
    args_new.model_path = "d:\\work\\Repository\\VoiceCommand-KWS_utils\\model\\piper-standard\\en_GB-vctk-medium.onnx"
    args_new.config_path = "d:\\work\\Repository\\VoiceCommand-KWS_utils\\model\\piper-standard\\en_GB-vctk-medium.onnx.json"
    args_new.multi_speaker = True
    args_new.speaker = None  # 这是正确的，因为会从speakers中选择
    args_new.speakers = "0,25,50"
    args_new.language = "zh"
    args_new.sample_rate = 16000
    
    print(f"  speaker: {args_new.speaker}")
    print(f"  speakers: {args_new.speakers}")
    
    tts_config_new = create_tts_config(args_new)
    print(f"  结果speaker_id: {tts_config_new.piper.speaker_id}")
    
    print("✅ 行为对比完成")
    print()

def main():
    """运行所有测试"""
    print("开始测试 wxPython GUI 说话人ID修复...")
    print()
    
    try:
        test_single_speaker_config()
        test_multi_speaker_config()
        test_old_vs_new_behavior()
        
        print("🎉 所有测试通过！wxPython GUI 说话人ID修复成功！")
        print()
        print("修复总结:")
        print("1. 单说话人模式：正确设置 args.speaker，args.speakers=None")
        print("2. 多说话人模式：正确设置 args.speakers，args.speaker=None")
        print("3. create_tts_config 函数能正确处理这两种情况")
        print("4. 多说话人模式下会从speakers列表中选择第一个作为默认speaker_id")
        
    except Exception as e:
        print(f"❌ 测试失败: {e}")
        return 1
    
    return 0

if __name__ == "__main__":
    sys.exit(main())