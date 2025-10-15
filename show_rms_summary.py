#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
显示WAV文件RMS分析结果汇总
"""

import json
import os
from pathlib import Path

def show_rms_summary():
    """显示RMS分析汇总"""
    report_file = "wav_rms_analysis_report.json"
    
    if not os.path.exists(report_file):
        print("❌ 找不到分析报告文件")
        return
    
    with open(report_file, 'r', encoding='utf-8') as f:
        report = json.load(f)
    
    stats = report['summary_stats']
    
    print("🎵 WAV文件RMS分析汇总报告")
    print("="*50)
    print(f"📁 总文件数: {stats['total_files']}")
    print(f"✅ 成功分析: {stats['successful_analyses']}")
    print(f"❌ 分析失败: {stats['failed_analyses']}")
    
    if stats['successful_analyses'] > 0:
        rms = stats['rms_stats']
        print(f"\n🔊 RMS统计:")
        print(f"  平均值: {rms['mean']:.6f}")
        print(f"  中位数: {rms['median']:.6f}")
        print(f"  标准差: {rms['std']:.6f}")
        print(f"  最小值: {rms['min']:.6f}")
        print(f"  最大值: {rms['max']:.6f}")
        print(f"  范围:   {rms['range']:.6f}")
        
        dur = stats['duration_stats']
        print(f"\n⏱️ 时长统计:")
        print(f"  平均时长: {dur['mean']:.2f}秒")
        print(f"  总时长:   {dur['total']:.2f}秒 ({dur['total']/60:.1f}分钟)")
        print(f"  最短:     {dur['min']:.2f}秒")
        print(f"  最长:     {dur['max']:.2f}秒")
        
        size = stats['file_size_stats']
        print(f"\n💾 文件大小统计:")
        print(f"  平均大小: {size['mean_mb']:.2f}MB")
        print(f"  总大小:   {size['total_mb']:.2f}MB")
    
    # 显示一些具体文件的例子
    results = report['detailed_results']
    
    print(f"\n📋 文件分布:")
    
    # 按目录分组统计
    dir_stats = {}
    for result in results:
        dir_path = str(Path(result['relative_path']).parent)
        if dir_path not in dir_stats:
            dir_stats[dir_path] = []
        dir_stats[dir_path].append(result['rms'])
    
    for dir_path, rms_values in dir_stats.items():
        if len(rms_values) > 0:
            avg_rms = sum(rms_values) / len(rms_values)
            print(f"  {dir_path}: {len(rms_values)}个文件, 平均RMS: {avg_rms:.6f}")
    
    # 显示RMS最高和最低的文件
    sorted_results = sorted(results, key=lambda x: x['rms'])
    
    print(f"\n📈 RMS值最高的5个文件:")
    for result in sorted_results[-5:]:
        print(f"  {result['file_name']}: RMS={result['rms']:.6f}")
    
    print(f"\n📉 RMS值最低的5个文件:")
    for result in sorted_results[:5]:
        print(f"  {result['file_name']}: RMS={result['rms']:.6f}")
    
    # 检查RIR效果
    print(f"\n🔍 RIR效果分析:")
    rir_files = [r for r in results if 'reverb' in r['file_name'] or 'rir' in r['file_name'].lower()]
    non_rir_files = [r for r in results if 'reverb' not in r['file_name'] and 'rir' not in r['file_name'].lower()]
    
    if rir_files and non_rir_files:
        rir_avg_rms = sum(r['rms'] for r in rir_files) / len(rir_files)
        non_rir_avg_rms = sum(r['rms'] for r in non_rir_files) / len(non_rir_files)
        
        print(f"  RIR处理文件: {len(rir_files)}个, 平均RMS: {rir_avg_rms:.6f}")
        print(f"  原始文件: {len(non_rir_files)}个, 平均RMS: {non_rir_avg_rms:.6f}")
        print(f"  RMS比值: {rir_avg_rms/non_rir_avg_rms:.3f}")
        
        if abs(rir_avg_rms - non_rir_avg_rms) > 0.001:
            print(f"  ✅ RIR效果明显 (RMS差异: {abs(rir_avg_rms - non_rir_avg_rms):.6f})")
        else:
            print(f"  ⚠️ RIR效果不明显 (RMS差异: {abs(rir_avg_rms - non_rir_avg_rms):.6f})")
    else:
        print("  ℹ️ 未检测到明确的RIR处理文件")

if __name__ == "__main__":
    show_rms_summary()