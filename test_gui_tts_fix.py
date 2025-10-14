#!/usr/bin/env python3
"""
测试修复后的GUI TTS功能
验证空白填充是否正常工作
"""

import os
import sys
from pathlib import Path
import soundfile as sf

# 添加项目根目录到路径
project_root = Path(__file__).parent
sys.path.insert(0, str(project_root))
sys.path.insert(0, str(project_root / "app"))

from app.modern_kws_gui import TTSEngine

def test_gui_tts_silence_padding():
    """测试GUI TTS的空白填充功能"""
    print("=== 测试修复后的GUI TTS空白填充功能 ===")
    
    # 创建输出目录
    output_dir = project_root / "output" / "gui_tts_test"
    output_dir.mkdir(parents=True, exist_ok=True)
    
    # 初始化TTS引擎
    tts_engine = TTSEngine()
    if not tts_engine.initialize():
        print("❌ TTS引擎初始化失败")
        return False
    
    print("✓ TTS引擎初始化成功")
    
    # 测试用例
    test_cases = [
        ("", "empty_text_should_be_1.6s.wav"),
        ("hi", "short_text_should_be_over_1.6s.wav"),
        ("hello world", "normal_text_should_be_over_1.6s.wav")
    ]
    
    results = []
    
    for text, filename in test_cases:
        output_path = output_dir / filename
        print(f"\n测试文本: '{text}' -> {filename}")
        
        # 合成语音
        success = tts_engine.synthesize(text, speaker_id=0, output_file=str(output_path))
        
        if success and output_path.exists():
            # 分析音频文件
            try:
                audio_data, sample_rate = sf.read(str(output_path))
                duration = len(audio_data) / sample_rate
                file_size = output_path.stat().st_size
                
                print(f"  ✓ 合成成功")
                print(f"  - 文件大小: {file_size:,} 字节")
                print(f"  - 采样率: {sample_rate} Hz")
                print(f"  - 时长: {duration:.3f} 秒")
                
                # 检查是否包含空白填充（应该 >= 1.6秒）
                expected_min_duration = 1.6
                if duration >= expected_min_duration:
                    print(f"  ✓ 空白填充正常 (>= {expected_min_duration}s)")
                    status = "PASS"
                else:
                    print(f"  ❌ 空白填充异常 (< {expected_min_duration}s)")
                    status = "FAIL"
                
                results.append({
                    "text": text,
                    "filename": filename,
                    "duration": duration,
                    "sample_rate": sample_rate,
                    "file_size": file_size,
                    "status": status
                })
                
            except Exception as e:
                print(f"  ❌ 音频分析失败: {e}")
                results.append({
                    "text": text,
                    "filename": filename,
                    "status": "ERROR",
                    "error": str(e)
                })
        else:
            print(f"  ❌ 合成失败")
            results.append({
                "text": text,
                "filename": filename,
                "status": "FAIL",
                "error": "合成失败"
            })
    
    # 总结结果
    print("\n" + "="*60)
    print("测试结果总结:")
    print("="*60)
    
    pass_count = sum(1 for r in results if r.get("status") == "PASS")
    total_count = len(results)
    
    for result in results:
        text_display = f"'{result['text']}'" if result['text'] else "'空文本'"
        status_symbol = "✓" if result.get("status") == "PASS" else "❌"
        print(f"{status_symbol} {text_display:15} -> {result['filename']}")
        
        if "duration" in result:
            print(f"    时长: {result['duration']:.3f}s, 采样率: {result['sample_rate']}Hz")
        if "error" in result:
            print(f"    错误: {result['error']}")
    
    print(f"\n总体结果: {pass_count}/{total_count} 测试通过")
    
    if pass_count == total_count:
        print("🎉 所有测试通过！GUI TTS空白填充功能修复成功！")
        return True
    else:
        print("⚠️  部分测试失败，需要进一步检查")
        return False

if __name__ == "__main__":
    test_gui_tts_silence_padding()