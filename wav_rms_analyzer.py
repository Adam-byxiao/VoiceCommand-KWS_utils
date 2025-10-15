#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
WAV文件RMS分析工具
用于检查音频文件的RMS值，验证音频处理质量
"""

import os
import sys
import numpy as np
import librosa
import pandas as pd
from pathlib import Path
from datetime import datetime
import json

# 添加项目根目录到Python路径
project_root = Path(__file__).parent
sys.path.insert(0, str(project_root))


class WAVRMSAnalyzer:
    """WAV文件RMS分析器"""
    
    def __init__(self):
        self.results = []
        self.summary_stats = {}
    
    def calculate_rms(self, audio_path):
        """计算音频文件的RMS值"""
        try:
            # 加载音频文件
            audio, sr = librosa.load(audio_path, sr=None)
            
            # 计算RMS
            rms = np.sqrt(np.mean(audio**2))
            
            # 计算其他统计信息
            max_amplitude = np.max(np.abs(audio))
            duration = len(audio) / sr
            
            return {
                'rms': float(rms),
                'max_amplitude': float(max_amplitude),
                'duration': float(duration),
                'sample_rate': int(sr),
                'samples': len(audio),
                'status': 'success'
            }
        except Exception as e:
            return {
                'rms': 0.0,
                'max_amplitude': 0.0,
                'duration': 0.0,
                'sample_rate': 0,
                'samples': 0,
                'status': f'error: {str(e)}'
            }
    
    def scan_directory(self, directory_path, recursive=True):
        """扫描目录中的所有WAV文件"""
        directory = Path(directory_path)
        
        if not directory.exists():
            print(f"❌ 目录不存在: {directory_path}")
            return []
        
        # 查找WAV文件
        if recursive:
            wav_files = list(directory.rglob("*.wav"))
        else:
            wav_files = list(directory.glob("*.wav"))
        
        print(f"📁 在 {directory_path} 中找到 {len(wav_files)} 个WAV文件")
        return wav_files
    
    def analyze_files(self, file_paths):
        """分析WAV文件列表"""
        print(f"🔍 开始分析 {len(file_paths)} 个WAV文件...")
        
        for i, file_path in enumerate(file_paths, 1):
            print(f"  [{i}/{len(file_paths)}] 分析: {file_path.name}")
            
            # 计算RMS
            audio_stats = self.calculate_rms(file_path)
            
            # 保存结果
            result = {
                'file_path': str(file_path),
                'file_name': file_path.name,
                'relative_path': str(file_path.relative_to(project_root)),
                'file_size_mb': file_path.stat().st_size / (1024 * 1024),
                **audio_stats
            }
            
            self.results.append(result)
            
            # 显示结果
            if audio_stats['status'] == 'success':
                print(f"    ✅ RMS: {audio_stats['rms']:.6f}, 时长: {audio_stats['duration']:.2f}s")
            else:
                print(f"    ❌ {audio_stats['status']}")
    
    def calculate_summary_stats(self):
        """计算汇总统计信息"""
        if not self.results:
            return
        
        # 过滤成功的结果
        successful_results = [r for r in self.results if r['status'] == 'success']
        
        if not successful_results:
            self.summary_stats = {'error': 'No successful analyses'}
            return
        
        # 提取RMS值
        rms_values = [r['rms'] for r in successful_results]
        durations = [r['duration'] for r in successful_results]
        file_sizes = [r['file_size_mb'] for r in successful_results]
        
        self.summary_stats = {
            'total_files': len(self.results),
            'successful_analyses': len(successful_results),
            'failed_analyses': len(self.results) - len(successful_results),
            'rms_stats': {
                'mean': float(np.mean(rms_values)),
                'median': float(np.median(rms_values)),
                'std': float(np.std(rms_values)),
                'min': float(np.min(rms_values)),
                'max': float(np.max(rms_values)),
                'range': float(np.max(rms_values) - np.min(rms_values))
            },
            'duration_stats': {
                'mean': float(np.mean(durations)),
                'median': float(np.median(durations)),
                'total': float(np.sum(durations)),
                'min': float(np.min(durations)),
                'max': float(np.max(durations))
            },
            'file_size_stats': {
                'mean_mb': float(np.mean(file_sizes)),
                'total_mb': float(np.sum(file_sizes)),
                'min_mb': float(np.min(file_sizes)),
                'max_mb': float(np.max(file_sizes))
            }
        }
    
    def print_summary(self):
        """打印汇总报告"""
        print("\n" + "="*60)
        print("📊 WAV文件RMS分析汇总报告")
        print("="*60)
        
        if 'error' in self.summary_stats:
            print(f"❌ {self.summary_stats['error']}")
            return
        
        stats = self.summary_stats
        
        print(f"📁 总文件数: {stats['total_files']}")
        print(f"✅ 成功分析: {stats['successful_analyses']}")
        print(f"❌ 分析失败: {stats['failed_analyses']}")
        
        if stats['successful_analyses'] > 0:
            print(f"\n🔊 RMS统计:")
            rms = stats['rms_stats']
            print(f"  平均值: {rms['mean']:.6f}")
            print(f"  中位数: {rms['median']:.6f}")
            print(f"  标准差: {rms['std']:.6f}")
            print(f"  最小值: {rms['min']:.6f}")
            print(f"  最大值: {rms['max']:.6f}")
            print(f"  范围:   {rms['range']:.6f}")
            
            print(f"\n⏱️ 时长统计:")
            dur = stats['duration_stats']
            print(f"  平均时长: {dur['mean']:.2f}秒")
            print(f"  总时长:   {dur['total']:.2f}秒 ({dur['total']/60:.1f}分钟)")
            print(f"  最短:     {dur['min']:.2f}秒")
            print(f"  最长:     {dur['max']:.2f}秒")
            
            print(f"\n💾 文件大小统计:")
            size = stats['file_size_stats']
            print(f"  平均大小: {size['mean_mb']:.2f}MB")
            print(f"  总大小:   {size['total_mb']:.2f}MB")
            print(f"  最小:     {size['min_mb']:.2f}MB")
            print(f"  最大:     {size['max_mb']:.2f}MB")
    
    def save_detailed_report(self, output_path="wav_rms_analysis_report.json"):
        """保存详细报告到JSON文件"""
        report = {
            'analysis_time': datetime.now().isoformat(),
            'summary_stats': self.summary_stats,
            'detailed_results': self.results
        }
        
        with open(output_path, 'w', encoding='utf-8') as f:
            json.dump(report, f, indent=2, ensure_ascii=False)
        
        print(f"\n💾 详细报告已保存到: {output_path}")
    
    def save_csv_report(self, output_path="wav_rms_analysis.csv"):
        """保存结果到CSV文件"""
        if not self.results:
            print("❌ 没有结果可保存")
            return
        
        df = pd.DataFrame(self.results)
        df.to_csv(output_path, index=False, encoding='utf-8')
        print(f"📊 CSV报告已保存到: {output_path}")


def main():
    """主函数"""
    print("🎵 WAV文件RMS分析工具")
    print("="*40)
    
    analyzer = WAVRMSAnalyzer()
    
    # 要分析的目录列表
    directories_to_check = [
        "d:/work/Repository/VoiceCommand-KWS_utils/output/positive",
        #"d:/work/Repository/VoiceCommand-KWS_utils/output",
        #"d:/work/Repository/VoiceCommand-KWS_utils/temp_gen",
        #"d:/work/Repository/VoiceCommand-KWS_utils/test_output"
    ]
    
    all_wav_files = []
    
    # 扫描所有目录
    for directory in directories_to_check:
        if Path(directory).exists():
            wav_files = analyzer.scan_directory(directory, recursive=True)
            all_wav_files.extend(wav_files)
        else:
            print(f"⚠️ 目录不存在，跳过: {directory}")
    
    if not all_wav_files:
        print("❌ 没有找到任何WAV文件！")
        
        # 尝试在整个项目中搜索
        print("\n🔍 在整个项目中搜索WAV文件...")
        project_wav_files = analyzer.scan_directory(project_root, recursive=True)
        
        if project_wav_files:
            print(f"✅ 在项目中找到 {len(project_wav_files)} 个WAV文件")
            all_wav_files = project_wav_files
        else:
            print("❌ 整个项目中都没有找到WAV文件")
            return
    
    # 分析文件
    analyzer.analyze_files(all_wav_files)
    
    # 计算统计信息
    analyzer.calculate_summary_stats()
    
    # 显示汇总报告
    analyzer.print_summary()
    
    # 保存报告
    analyzer.save_detailed_report()
    
    # 如果有pandas，保存CSV
    try:
        analyzer.save_csv_report()
    except Exception as e:
        print(f"⚠️ 无法保存CSV报告: {e}")
    
    # 特别关注RMS异常的文件
    if analyzer.results:
        print(f"\n🔍 RMS值分析:")
        successful_results = [r for r in analyzer.results if r['status'] == 'success']
        
        if successful_results:
            # 按RMS值排序
            sorted_by_rms = sorted(successful_results, key=lambda x: x['rms'])
            
            print(f"\n📈 RMS值最高的5个文件:")
            for result in sorted_by_rms[-5:]:
                print(f"  {result['file_name']}: RMS={result['rms']:.6f}")
            
            print(f"\n📉 RMS值最低的5个文件:")
            for result in sorted_by_rms[:5]:
                print(f"  {result['file_name']}: RMS={result['rms']:.6f}")
            
            # 检查异常值
            rms_values = [r['rms'] for r in successful_results]
            mean_rms = np.mean(rms_values)
            std_rms = np.std(rms_values)
            
            print(f"\n⚠️ 可能的异常文件 (RMS偏离平均值超过2个标准差):")
            anomaly_count = 0
            for result in successful_results:
                if abs(result['rms'] - mean_rms) > 2 * std_rms:
                    print(f"  {result['file_name']}: RMS={result['rms']:.6f} (偏离: {abs(result['rms'] - mean_rms)/std_rms:.1f}σ)")
                    anomaly_count += 1
            
            if anomaly_count == 0:
                print("  ✅ 没有发现异常文件")


if __name__ == "__main__":
    main()