#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
数据集管理器模块
================

用于管理和操作KWS测试数据集，包括：
- 数据集加载和验证
- 数据集统计和分析
- 数据集格式转换
- 数据集合并和分割
"""

import os
import json
import logging
from typing import List, Dict, Optional, Union, Tuple
from pathlib import Path
import numpy as np
import pandas as pd
import soundfile as sf
from dataclasses import dataclass
import matplotlib.pyplot as plt
import seaborn as sns


@dataclass
class DatasetStats:
    """数据集统计信息"""
    total_samples: int
    positive_samples: int
    negative_samples: int
    train_samples: int
    val_samples: int
    test_samples: int
    total_duration: float
    avg_duration: float
    sample_rate: int
    speakers: List[str]
    wake_words: List[str]


class DatasetManager:
    """数据集管理器主类"""
    
    def __init__(self):
        """初始化数据集管理器"""
        self.logger = logging.getLogger(__name__)
        self.dataset_info = None
        self.samples = None
    
    def load_dataset(self, dataset_file: str) -> bool:
        """
        加载数据集
        
        Args:
            dataset_file: 数据集文件路径
            
        Returns:
            bool: 加载是否成功
        """
        try:
            if not os.path.exists(dataset_file):
                self.logger.error(f"数据集文件不存在: {dataset_file}")
                return False
            
            with open(dataset_file, 'r', encoding='utf-8') as f:
                self.dataset_info = json.load(f)
            
            # 验证数据集格式
            if not self._validate_dataset():
                return False
            
            # 提取所有样本
            self.samples = []
            for split_name, split_samples in self.dataset_info["splits"].items():
                for sample in split_samples:
                    sample["split"] = split_name
                    self.samples.append(sample)
            
            self.logger.info(f"数据集加载成功: {len(self.samples)} 个样本")
            return True
            
        except Exception as e:
            self.logger.error(f"加载数据集失败: {e}")
            return False
    
    def _validate_dataset(self) -> bool:
        """验证数据集格式"""
        try:
            # 检查必要字段
            required_fields = ["metadata", "config", "statistics", "splits"]
            for field in required_fields:
                if field not in self.dataset_info:
                    self.logger.error(f"数据集缺少必要字段: {field}")
                    return False
            
            # 检查分割
            required_splits = ["train", "val", "test"]
            for split in required_splits:
                if split not in self.dataset_info["splits"]:
                    self.logger.error(f"数据集缺少分割: {split}")
                    return False
            
            # 验证样本文件是否存在
            missing_files = []
            for split_samples in self.dataset_info["splits"].values():
                for sample in split_samples:
                    if "output_path" in sample and not os.path.exists(sample["output_path"]):
                        missing_files.append(sample["output_path"])
            
            if missing_files:
                self.logger.warning(f"发现 {len(missing_files)} 个缺失的音频文件")
                if len(missing_files) <= 5:  # 只显示前5个
                    for file in missing_files:
                        self.logger.warning(f"缺失文件: {file}")
            
            return True
            
        except Exception as e:
            self.logger.error(f"数据集验证失败: {e}")
            return False
    
    def get_statistics(self) -> DatasetStats:
        """
        获取数据集统计信息
        
        Returns:
            DatasetStats: 统计信息对象
        """
        if not self.samples:
            raise ValueError("数据集未加载")
        
        # 基本统计
        total_samples = len(self.samples)
        positive_samples = sum(1 for s in self.samples if s.get("label") == 1)
        negative_samples = sum(1 for s in self.samples if s.get("label") == 0)
        
        # 分割统计
        train_samples = sum(1 for s in self.samples if s.get("split") == "train")
        val_samples = sum(1 for s in self.samples if s.get("split") == "val")
        test_samples = sum(1 for s in self.samples if s.get("split") == "test")
        
        # 音频统计
        durations = []
        sample_rates = []
        
        for sample in self.samples:
            if "output_path" in sample and os.path.exists(sample["output_path"]):
                try:
                    info = sf.info(sample["output_path"])
                    durations.append(info.duration)
                    sample_rates.append(info.samplerate)
                except:
                    pass
        
        total_duration = sum(durations) if durations else 0
        avg_duration = np.mean(durations) if durations else 0
        sample_rate = sample_rates[0] if sample_rates else 0
        
        # 说话人和唤醒词
        speakers = list(set(s.get("speaker") for s in self.samples if s.get("speaker")))
        wake_words = list(set(s.get("wake_word") for s in self.samples if s.get("wake_word")))
        
        return DatasetStats(
            total_samples=total_samples,
            positive_samples=positive_samples,
            negative_samples=negative_samples,
            train_samples=train_samples,
            val_samples=val_samples,
            test_samples=test_samples,
            total_duration=total_duration,
            avg_duration=avg_duration,
            sample_rate=sample_rate,
            speakers=speakers,
            wake_words=wake_words
        )
    
    def create_dataframe(self) -> pd.DataFrame:
        """
        创建pandas DataFrame
        
        Returns:
            pd.DataFrame: 数据集DataFrame
        """
        if not self.samples:
            raise ValueError("数据集未加载")
        
        # 提取关键信息
        data = []
        for sample in self.samples:
            row = {
                "file_path": sample.get("output_path", ""),
                "label": sample.get("label", 0),
                "split": sample.get("split", ""),
                "sample_type": sample.get("sample_type", ""),
                "is_wake_word": sample.get("is_wake_word", False),
                "wake_word": sample.get("wake_word", ""),
                "speaker": sample.get("speaker", ""),
                "text": sample.get("text", ""),
                "is_augmented": sample.get("is_augmented", False),
                "source": sample.get("source", ""),
            }
            
            # 添加音频信息
            if "output_path" in sample and os.path.exists(sample["output_path"]):
                try:
                    info = sf.info(sample["output_path"])
                    row["duration"] = info.duration
                    row["sample_rate"] = info.samplerate
                    row["channels"] = info.channels
                    row["file_exists"] = True
                except:
                    row["duration"] = 0
                    row["sample_rate"] = 0
                    row["channels"] = 0
                    row["file_exists"] = False
            else:
                row["duration"] = 0
                row["sample_rate"] = 0
                row["channels"] = 0
                row["file_exists"] = False
            
            data.append(row)
        
        return pd.DataFrame(data)
    
    def export_to_csv(self, output_file: str) -> bool:
        """
        导出数据集到CSV文件
        
        Args:
            output_file: 输出CSV文件路径
            
        Returns:
            bool: 导出是否成功
        """
        try:
            df = self.create_dataframe()
            df.to_csv(output_file, index=False, encoding='utf-8')
            self.logger.info(f"数据集导出到CSV: {output_file}")
            return True
        except Exception as e:
            self.logger.error(f"导出CSV失败: {e}")
            return False
    
    def generate_report(self, output_dir: str) -> str:
        """
        生成数据集分析报告
        
        Args:
            output_dir: 输出目录
            
        Returns:
            str: 报告文件路径
        """
        if not self.samples:
            raise ValueError("数据集未加载")
        
        os.makedirs(output_dir, exist_ok=True)
        
        # 获取统计信息
        stats = self.get_statistics()
        df = self.create_dataframe()
        
        # 生成报告内容
        report_content = self._generate_report_content(stats, df)
        
        # 保存报告
        report_file = os.path.join(output_dir, "dataset_report.md")
        with open(report_file, 'w', encoding='utf-8') as f:
            f.write(report_content)
        
        # 生成图表
        self._generate_plots(df, output_dir)
        
        self.logger.info(f"数据集报告生成完成: {report_file}")
        return report_file
    
    def _generate_report_content(self, stats: DatasetStats, df: pd.DataFrame) -> str:
        """生成报告内容"""
        report = f"""# KWS数据集分析报告

## 基本信息

- **总样本数**: {stats.total_samples:,}
- **正样本数**: {stats.positive_samples:,} ({stats.positive_samples/stats.total_samples*100:.1f}%)
- **负样本数**: {stats.negative_samples:,} ({stats.negative_samples/stats.total_samples*100:.1f}%)
- **总时长**: {stats.total_duration/3600:.2f} 小时
- **平均时长**: {stats.avg_duration:.2f} 秒
- **采样率**: {stats.sample_rate} Hz

## 数据分割

- **训练集**: {stats.train_samples:,} 样本 ({stats.train_samples/stats.total_samples*100:.1f}%)
- **验证集**: {stats.val_samples:,} 样本 ({stats.val_samples/stats.total_samples*100:.1f}%)
- **测试集**: {stats.test_samples:,} 样本 ({stats.test_samples/stats.total_samples*100:.1f}%)

## 唤醒词

"""
        
        for i, wake_word in enumerate(stats.wake_words, 1):
            count = sum(1 for s in self.samples if s.get("wake_word") == wake_word)
            report += f"- **{wake_word}**: {count:,} 样本\n"
        
        report += f"\n## 说话人\n\n"
        
        for i, speaker in enumerate(stats.speakers, 1):
            count = sum(1 for s in self.samples if s.get("speaker") == speaker)
            report += f"- **{speaker or 'Unknown'}**: {count:,} 样本\n"
        
        # 数据质量检查
        missing_files = df[~df["file_exists"]].shape[0]
        augmented_samples = df[df["is_augmented"]].shape[0]
        
        report += f"""
## 数据质量

- **缺失文件**: {missing_files:,} 个
- **增强样本**: {augmented_samples:,} 个 ({augmented_samples/stats.total_samples*100:.1f}%)
- **原始样本**: {stats.total_samples - augmented_samples:,} 个

## 时长分布

- **最短时长**: {df['duration'].min():.2f} 秒
- **最长时长**: {df['duration'].max():.2f} 秒
- **中位数时长**: {df['duration'].median():.2f} 秒
- **标准差**: {df['duration'].std():.2f} 秒

## 文件格式

"""
        
        # 文件格式统计
        format_counts = {}
        for sample in self.samples:
            if "output_path" in sample:
                ext = os.path.splitext(sample["output_path"])[1].lower()
                format_counts[ext] = format_counts.get(ext, 0) + 1
        
        for fmt, count in format_counts.items():
            report += f"- **{fmt}**: {count:,} 文件\n"
        
        return report
    
    def _generate_plots(self, df: pd.DataFrame, output_dir: str):
        """生成统计图表"""
        try:
            plt.style.use('default')
            
            # 1. 标签分布饼图
            fig, axes = plt.subplots(2, 2, figsize=(15, 12))
            
            # 标签分布
            label_counts = df['label'].value_counts()
            axes[0, 0].pie(label_counts.values, labels=['负样本', '正样本'], autopct='%1.1f%%')
            axes[0, 0].set_title('标签分布')
            
            # 分割分布
            split_counts = df['split'].value_counts()
            axes[0, 1].bar(split_counts.index, split_counts.values)
            axes[0, 1].set_title('数据分割分布')
            axes[0, 1].set_ylabel('样本数')
            
            # 时长分布
            axes[1, 0].hist(df['duration'], bins=30, alpha=0.7)
            axes[1, 0].set_title('时长分布')
            axes[1, 0].set_xlabel('时长 (秒)')
            axes[1, 0].set_ylabel('频次')
            
            # 唤醒词分布
            wake_word_counts = df[df['wake_word'] != '']['wake_word'].value_counts()
            if len(wake_word_counts) > 0:
                axes[1, 1].bar(range(len(wake_word_counts)), wake_word_counts.values)
                axes[1, 1].set_title('唤醒词分布')
                axes[1, 1].set_ylabel('样本数')
                axes[1, 1].set_xticks(range(len(wake_word_counts)))
                axes[1, 1].set_xticklabels(wake_word_counts.index, rotation=45)
            
            plt.tight_layout()
            plt.savefig(os.path.join(output_dir, 'dataset_overview.png'), dpi=300, bbox_inches='tight')
            plt.close()
            
            # 2. 详细分析图
            if len(df) > 0:
                fig, axes = plt.subplots(2, 2, figsize=(15, 12))
                
                # 按分割的标签分布
                split_label_crosstab = pd.crosstab(df['split'], df['label'])
                split_label_crosstab.plot(kind='bar', ax=axes[0, 0])
                axes[0, 0].set_title('各分割中的标签分布')
                axes[0, 0].set_ylabel('样本数')
                axes[0, 0].legend(['负样本', '正样本'])
                
                # 增强样本分布
                aug_counts = df['is_augmented'].value_counts()
                axes[0, 1].pie(aug_counts.values, labels=['原始', '增强'], autopct='%1.1f%%')
                axes[0, 1].set_title('增强样本分布')
                
                # 说话人分布（如果有）
                speaker_counts = df[df['speaker'] != '']['speaker'].value_counts()
                if len(speaker_counts) > 0:
                    top_speakers = speaker_counts.head(10)  # 只显示前10个
                    axes[1, 0].bar(range(len(top_speakers)), top_speakers.values)
                    axes[1, 0].set_title('说话人分布 (Top 10)')
                    axes[1, 0].set_ylabel('样本数')
                    axes[1, 0].set_xticks(range(len(top_speakers)))
                    axes[1, 0].set_xticklabels(top_speakers.index, rotation=45)
                
                # 时长箱线图（按标签）
                positive_durations = df[df['label'] == 1]['duration']
                negative_durations = df[df['label'] == 0]['duration']
                
                box_data = [negative_durations.dropna(), positive_durations.dropna()]
                axes[1, 1].boxplot(box_data, labels=['负样本', '正样本'])
                axes[1, 1].set_title('时长分布（按标签）')
                axes[1, 1].set_ylabel('时长 (秒)')
                
                plt.tight_layout()
                plt.savefig(os.path.join(output_dir, 'dataset_detailed.png'), dpi=300, bbox_inches='tight')
                plt.close()
            
        except Exception as e:
            self.logger.error(f"生成图表失败: {e}")
    
    def filter_samples(self, 
                      split: Optional[str] = None,
                      label: Optional[int] = None,
                      wake_word: Optional[str] = None,
                      speaker: Optional[str] = None,
                      is_augmented: Optional[bool] = None) -> List[Dict]:
        """
        过滤样本
        
        Args:
            split: 数据分割
            label: 标签
            wake_word: 唤醒词
            speaker: 说话人
            is_augmented: 是否增强
            
        Returns:
            List[Dict]: 过滤后的样本列表
        """
        if not self.samples:
            return []
        
        filtered = self.samples.copy()
        
        if split is not None:
            filtered = [s for s in filtered if s.get("split") == split]
        
        if label is not None:
            filtered = [s for s in filtered if s.get("label") == label]
        
        if wake_word is not None:
            filtered = [s for s in filtered if s.get("wake_word") == wake_word]
        
        if speaker is not None:
            filtered = [s for s in filtered if s.get("speaker") == speaker]
        
        if is_augmented is not None:
            filtered = [s for s in filtered if s.get("is_augmented", False) == is_augmented]
        
        return filtered
    
    def create_test_list(self, output_file: str, split: str = "test") -> str:
        """
        创建测试列表文件
        
        Args:
            output_file: 输出文件路径
            split: 数据分割
            
        Returns:
            str: 测试列表文件路径
        """
        test_samples = self.filter_samples(split=split)
        
        test_list = []
        for sample in test_samples:
            test_item = {
                "file": sample.get("output_path", ""),
                "label": sample.get("label", 0),
                "wake_word": sample.get("wake_word", ""),
                "speaker": sample.get("speaker", ""),
                "duration": 0,  # 将在播放时计算
                "expected_result": "detected" if sample.get("label") == 1 else "not_detected"
            }
            test_list.append(test_item)
        
        with open(output_file, 'w', encoding='utf-8') as f:
            json.dump(test_list, f, ensure_ascii=False, indent=2)
        
        self.logger.info(f"测试列表创建完成: {output_file}, {len(test_list)} 个样本")
        return output_file


def main():
    """测试函数"""
    import argparse
    
    parser = argparse.ArgumentParser(description="数据集管理器测试")
    parser.add_argument("--dataset", type=str, required=True, help="数据集文件路径")
    parser.add_argument("--output-dir", type=str, default="dataset_analysis", help="输出目录")
    parser.add_argument("--export-csv", action="store_true", help="导出CSV文件")
    
    args = parser.parse_args()
    
    # 配置日志
    logging.basicConfig(level=logging.INFO)
    
    # 创建数据集管理器
    manager = DatasetManager()
    
    # 加载数据集
    if not manager.load_dataset(args.dataset):
        print("数据集加载失败")
        return
    
    # 获取统计信息
    stats = manager.get_statistics()
    print(f"数据集统计:")
    print(f"  总样本: {stats.total_samples}")
    print(f"  正样本: {stats.positive_samples}")
    print(f"  负样本: {stats.negative_samples}")
    print(f"  总时长: {stats.total_duration/3600:.2f} 小时")
    
    # 生成报告
    os.makedirs(args.output_dir, exist_ok=True)
    report_file = manager.generate_report(args.output_dir)
    print(f"分析报告: {report_file}")
    
    # 导出CSV
    if args.export_csv:
        csv_file = os.path.join(args.output_dir, "dataset.csv")
        manager.export_to_csv(csv_file)
        print(f"CSV文件: {csv_file}")
    
    # 创建测试列表
    test_list_file = os.path.join(args.output_dir, "test_list.json")
    manager.create_test_list(test_list_file)
    print(f"测试列表: {test_list_file}")


if __name__ == "__main__":
    main()