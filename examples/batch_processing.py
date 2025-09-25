#!/usr/bin/env python3
"""
批量处理示例

演示如何使用KWS工具进行批量音频处理、数据生成和分析
"""

import os
import sys
from pathlib import Path
import time
import json
from datetime import datetime
from concurrent.futures import ThreadPoolExecutor, as_completed
import threading

# 添加项目根目录到Python路径
project_root = Path(__file__).parent.parent
sys.path.insert(0, str(project_root))

from kws_utils.data_generator import DataGenerator, DataGenerationConfig
from kws_utils.data_generator.tts_generator import TTSGenerator, TTSConfig
from kws_utils.data_generator.noise_augmenter import NoiseAugmenter, AugmentationConfig
from kws_utils.data_generator.dataset_manager import DatasetManager
from kws_utils.utils import ConfigManager, FileUtils, AudioUtils
from kws_utils.utils.logger import get_logger


class BatchProcessor:
    """批量处理器"""
    
    def __init__(self, config_file: str):
        self.config_manager = ConfigManager(config_file)
        self.config = self.config_manager.get_config()
        self.logger = get_logger("batch_processor")
        
        # 创建组件
        self.data_generator = None
        self.dataset_manager = None
        
        # 统计信息
        self.stats = {
            'start_time': None,
            'end_time': None,
            'total_files_processed': 0,
            'successful_files': 0,
            'failed_files': 0,
            'total_audio_duration': 0.0,
            'processing_errors': []
        }
        
        # 线程锁
        self._lock = threading.Lock()
    
    def initialize(self):
        """初始化处理器"""
        self.logger.info("初始化批量处理器...")
        
        try:
            # 创建数据生成器
            data_gen_config = DataGenerationConfig.from_dict(self.config.get('data_generation', {}))
            self.data_generator = DataGenerator(data_gen_config)
            
            # 创建数据集管理器
            self.dataset_manager = DatasetManager()
            
            self.logger.info("批量处理器初始化完成")
            
        except Exception as e:
            self.logger.error(f"初始化失败: {str(e)}")
            raise
    
    def process_text_list(self, text_list: list, output_dir: Path, 
                         max_workers: int = 4) -> dict:
        """批量处理文本列表，生成音频"""
        self.logger.info(f"开始批量处理 {len(text_list)} 个文本")
        
        self.stats['start_time'] = time.time()
        output_dir.mkdir(parents=True, exist_ok=True)
        
        results = {
            'successful': [],
            'failed': [],
            'audio_files': []
        }
        
        # 使用线程池并行处理
        with ThreadPoolExecutor(max_workers=max_workers) as executor:
            # 提交任务
            future_to_text = {}
            for i, text in enumerate(text_list):
                future = executor.submit(self._process_single_text, text, output_dir, i)
                future_to_text[future] = (i, text)
            
            # 收集结果
            for future in as_completed(future_to_text):
                text_index, text = future_to_text[future]
                
                try:
                    result = future.result()
                    
                    with self._lock:
                        self.stats['total_files_processed'] += 1
                        
                        if result['success']:
                            self.stats['successful_files'] += 1
                            results['successful'].append(result)
                            results['audio_files'].append(result['audio_file'])
                            
                            if 'duration' in result:
                                self.stats['total_audio_duration'] += result['duration']
                        else:
                            self.stats['failed_files'] += 1
                            results['failed'].append(result)
                            self.stats['processing_errors'].append(result['error'])
                    
                    self.logger.info(f"处理完成 [{text_index+1}/{len(text_list)}]: "
                                   f"{'成功' if result['success'] else '失败'}")
                    
                except Exception as e:
                    with self._lock:
                        self.stats['total_files_processed'] += 1
                        self.stats['failed_files'] += 1
                        error_msg = f"处理文本 '{text}' 时发生异常: {str(e)}"
                        self.stats['processing_errors'].append(error_msg)
                        
                        results['failed'].append({
                            'text': text,
                            'index': text_index,
                            'success': False,
                            'error': error_msg
                        })
                    
                    self.logger.error(f"处理异常 [{text_index+1}/{len(text_list)}]: {str(e)}")
        
        self.stats['end_time'] = time.time()
        
        self.logger.info(f"批量文本处理完成: 成功 {self.stats['successful_files']}, "
                        f"失败 {self.stats['failed_files']}")
        
        return results
    
    def _process_single_text(self, text: str, output_dir: Path, index: int) -> dict:
        """处理单个文本"""
        try:
            # 生成音频文件名
            safe_text = "".join(c for c in text[:20] if c.isalnum() or c in (' ', '-', '_')).strip()
            safe_text = safe_text.replace(' ', '_')
            audio_filename = f"audio_{index:04d}_{safe_text}.wav"
            audio_file = output_dir / audio_filename
            
            # 使用TTS生成音频
            tts_config = TTSConfig.from_dict(self.config.get('tts', {}))
            tts_generator = TTSGenerator(tts_config)
            
            # 生成音频
            success = tts_generator.synthesize_single(text, str(audio_file))
            
            if success and audio_file.exists():
                # 获取音频信息
                audio_info = AudioUtils.get_audio_info(str(audio_file))
                
                return {
                    'success': True,
                    'text': text,
                    'index': index,
                    'audio_file': str(audio_file),
                    'duration': audio_info.get('duration', 0.0),
                    'sample_rate': audio_info.get('sample_rate', 0),
                    'channels': audio_info.get('channels', 0)
                }
            else:
                return {
                    'success': False,
                    'text': text,
                    'index': index,
                    'error': 'TTS合成失败或文件未生成'
                }
                
        except Exception as e:
            return {
                'success': False,
                'text': text,
                'index': index,
                'error': str(e)
            }
    
    def batch_augment_audio(self, audio_files: list, output_dir: Path,
                           max_workers: int = 2) -> dict:
        """批量音频增强"""
        self.logger.info(f"开始批量音频增强，处理 {len(audio_files)} 个文件")
        
        output_dir.mkdir(parents=True, exist_ok=True)
        
        results = {
            'successful': [],
            'failed': [],
            'augmented_files': []
        }
        
        # 创建噪声增强器
        aug_config = AugmentationConfig.from_dict(self.config.get('augmentation', {}))
        augmenter = NoiseAugmenter(aug_config)
        
        # 使用线程池并行处理
        with ThreadPoolExecutor(max_workers=max_workers) as executor:
            # 提交任务
            future_to_file = {}
            for i, audio_file in enumerate(audio_files):
                future = executor.submit(self._augment_single_audio, 
                                       audio_file, output_dir, augmenter, i)
                future_to_file[future] = (i, audio_file)
            
            # 收集结果
            for future in as_completed(future_to_file):
                file_index, audio_file = future_to_file[future]
                
                try:
                    result = future.result()
                    
                    if result['success']:
                        results['successful'].append(result)
                        results['augmented_files'].extend(result['output_files'])
                    else:
                        results['failed'].append(result)
                    
                    self.logger.info(f"增强完成 [{file_index+1}/{len(audio_files)}]: "
                                   f"{'成功' if result['success'] else '失败'}")
                    
                except Exception as e:
                    results['failed'].append({
                        'input_file': audio_file,
                        'index': file_index,
                        'success': False,
                        'error': str(e)
                    })
                    
                    self.logger.error(f"增强异常 [{file_index+1}/{len(audio_files)}]: {str(e)}")
        
        self.logger.info(f"批量音频增强完成: 成功 {len(results['successful'])}, "
                        f"失败 {len(results['failed'])}")
        
        return results
    
    def _augment_single_audio(self, audio_file: str, output_dir: Path, 
                             augmenter: NoiseAugmenter, index: int) -> dict:
        """增强单个音频文件"""
        try:
            input_path = Path(audio_file)
            if not input_path.exists():
                return {
                    'success': False,
                    'input_file': audio_file,
                    'index': index,
                    'error': '输入文件不存在'
                }
            
            # 生成输出文件名
            base_name = input_path.stem
            output_files = []
            
            # 应用不同的增强技术
            augmentation_types = ['noise', 'reverb', 'distortion', 'speed']
            
            for aug_type in augmentation_types:
                output_filename = f"{base_name}_{aug_type}.wav"
                output_file = output_dir / output_filename
                
                # 应用增强
                success = augmenter.apply_augmentation(
                    str(input_path), str(output_file), aug_type
                )
                
                if success and output_file.exists():
                    output_files.append(str(output_file))
            
            if output_files:
                return {
                    'success': True,
                    'input_file': audio_file,
                    'index': index,
                    'output_files': output_files,
                    'augmentation_count': len(output_files)
                }
            else:
                return {
                    'success': False,
                    'input_file': audio_file,
                    'index': index,
                    'error': '所有增强操作都失败'
                }
                
        except Exception as e:
            return {
                'success': False,
                'input_file': audio_file,
                'index': index,
                'error': str(e)
            }
    
    def analyze_batch_results(self, results: dict, output_dir: Path) -> dict:
        """分析批量处理结果"""
        self.logger.info("分析批量处理结果...")
        
        analysis = {
            'summary': {
                'total_processing_time': self.stats['end_time'] - self.stats['start_time'] if self.stats['end_time'] else 0,
                'total_files_processed': self.stats['total_files_processed'],
                'successful_files': self.stats['successful_files'],
                'failed_files': self.stats['failed_files'],
                'success_rate': self.stats['successful_files'] / max(self.stats['total_files_processed'], 1),
                'total_audio_duration': self.stats['total_audio_duration'],
                'average_processing_speed': 0
            },
            'file_statistics': {},
            'error_analysis': {},
            'recommendations': []
        }
        
        # 计算平均处理速度
        if self.stats['total_audio_duration'] > 0 and analysis['summary']['total_processing_time'] > 0:
            analysis['summary']['average_processing_speed'] = (
                self.stats['total_audio_duration'] / analysis['summary']['total_processing_time']
            )
        
        # 分析成功的文件
        if 'successful' in results:
            successful_files = results['successful']
            
            if successful_files:
                durations = [f.get('duration', 0) for f in successful_files if 'duration' in f]
                sample_rates = [f.get('sample_rate', 0) for f in successful_files if 'sample_rate' in f]
                
                analysis['file_statistics'] = {
                    'count': len(successful_files),
                    'total_duration': sum(durations),
                    'average_duration': sum(durations) / len(durations) if durations else 0,
                    'min_duration': min(durations) if durations else 0,
                    'max_duration': max(durations) if durations else 0,
                    'common_sample_rates': list(set(sample_rates)) if sample_rates else []
                }
        
        # 分析错误
        if self.stats['processing_errors']:
            error_types = {}
            for error in self.stats['processing_errors']:
                error_key = error.split(':')[0] if ':' in error else 'Unknown'
                error_types[error_key] = error_types.get(error_key, 0) + 1
            
            analysis['error_analysis'] = {
                'total_errors': len(self.stats['processing_errors']),
                'error_types': error_types,
                'most_common_error': max(error_types.items(), key=lambda x: x[1])[0] if error_types else None
            }
        
        # 生成建议
        if analysis['summary']['success_rate'] < 0.8:
            analysis['recommendations'].append("成功率较低，建议检查输入数据质量和配置参数")
        
        if analysis['summary']['average_processing_speed'] < 1.0:
            analysis['recommendations'].append("处理速度较慢，建议优化配置或增加并行处理线程")
        
        if analysis['error_analysis'].get('total_errors', 0) > 0:
            analysis['recommendations'].append("存在处理错误，建议查看错误日志并调整参数")
        
        # 保存分析结果
        analysis_file = output_dir / "batch_analysis.json"
        FileUtils.write_json_file(str(analysis_file), analysis)
        
        self.logger.info(f"批量处理分析完成，结果保存到: {analysis_file}")
        
        return analysis
    
    def generate_batch_report(self, results: dict, analysis: dict, output_dir: Path):
        """生成批量处理报告"""
        self.logger.info("生成批量处理报告...")
        
        report_file = output_dir / "batch_processing_report.txt"
        
        with open(report_file, 'w', encoding='utf-8') as f:
            f.write("KWS工具批量处理报告\n")
            f.write("=" * 50 + "\n\n")
            
            # 基本信息
            f.write(f"处理时间: {datetime.fromtimestamp(self.stats['start_time']).strftime('%Y-%m-%d %H:%M:%S')}\n")
            f.write(f"总耗时: {analysis['summary']['total_processing_time']:.2f}秒\n")
            f.write(f"配置文件: {self.config_manager.config_file}\n\n")
            
            # 处理概要
            f.write("处理概要:\n")
            f.write(f"  总文件数: {analysis['summary']['total_files_processed']}\n")
            f.write(f"  成功文件: {analysis['summary']['successful_files']}\n")
            f.write(f"  失败文件: {analysis['summary']['failed_files']}\n")
            f.write(f"  成功率: {analysis['summary']['success_rate']:.1%}\n")
            f.write(f"  总音频时长: {analysis['summary']['total_audio_duration']:.2f}秒\n")
            f.write(f"  平均处理速度: {analysis['summary']['average_processing_speed']:.2f}x\n\n")
            
            # 文件统计
            if analysis['file_statistics']:
                stats = analysis['file_statistics']
                f.write("文件统计:\n")
                f.write(f"  平均时长: {stats['average_duration']:.2f}秒\n")
                f.write(f"  最短时长: {stats['min_duration']:.2f}秒\n")
                f.write(f"  最长时长: {stats['max_duration']:.2f}秒\n")
                f.write(f"  采样率: {', '.join(map(str, stats['common_sample_rates']))}\n\n")
            
            # 错误分析
            if analysis['error_analysis']:
                error_analysis = analysis['error_analysis']
                f.write("错误分析:\n")
                f.write(f"  总错误数: {error_analysis['total_errors']}\n")
                f.write(f"  最常见错误: {error_analysis.get('most_common_error', 'N/A')}\n")
                f.write("  错误类型分布:\n")
                for error_type, count in error_analysis['error_types'].items():
                    f.write(f"    {error_type}: {count}\n")
                f.write("\n")
            
            # 建议
            if analysis['recommendations']:
                f.write("优化建议:\n")
                for i, recommendation in enumerate(analysis['recommendations'], 1):
                    f.write(f"  {i}. {recommendation}\n")
                f.write("\n")
            
            # 详细结果
            if 'successful' in results and results['successful']:
                f.write("成功处理的文件:\n")
                for i, result in enumerate(results['successful'][:10], 1):  # 只显示前10个
                    f.write(f"  {i:2d}. {os.path.basename(result.get('audio_file', 'N/A'))}\n")
                    f.write(f"      文本: {result.get('text', 'N/A')[:50]}...\n")
                    f.write(f"      时长: {result.get('duration', 0):.2f}s\n")
                
                if len(results['successful']) > 10:
                    f.write(f"  ... 还有 {len(results['successful']) - 10} 个文件\n")
                f.write("\n")
            
            if 'failed' in results and results['failed']:
                f.write("处理失败的文件:\n")
                for i, result in enumerate(results['failed'][:5], 1):  # 只显示前5个
                    f.write(f"  {i:2d}. 文本: {result.get('text', 'N/A')[:50]}...\n")
                    f.write(f"      错误: {result.get('error', 'N/A')}\n")
                
                if len(results['failed']) > 5:
                    f.write(f"  ... 还有 {len(results['failed']) - 5} 个失败文件\n")
        
        self.logger.info(f"批量处理报告已保存到: {report_file}")


def main():
    """批量处理示例"""
    # 设置日志
    logger = get_logger("batch_processing")
    logger.info("开始批量处理示例")
    
    try:
        # 1. 加载配置
        config_file = project_root / "configs" / "quick_test_config.yaml"
        
        # 2. 创建批量处理器
        processor = BatchProcessor(str(config_file))
        processor.initialize()
        
        # 3. 创建输出目录
        output_dir = project_root / "output" / "batch_processing"
        output_dir.mkdir(parents=True, exist_ok=True)
        
        # 4. 准备测试文本列表
        test_texts = [
            "你好小助手",
            "打开音乐",
            "关闭灯光",
            "设置闹钟",
            "播放新闻",
            "查看天气",
            "发送消息",
            "拍照",
            "录音",
            "导航回家",
            "这是一段普通的对话",
            "今天天气真不错",
            "我要去超市买东西",
            "明天有什么安排",
            "请帮我查询一下"
        ]
        
        logger.info(f"准备处理 {len(test_texts)} 个文本")
        
        # 5. 批量生成音频
        audio_output_dir = output_dir / "generated_audio"
        results = processor.process_text_list(test_texts, audio_output_dir, max_workers=2)
        
        logger.info(f"音频生成完成: 成功 {len(results['successful'])}, 失败 {len(results['failed'])}")
        
        # 6. 批量音频增强（如果有成功生成的音频）
        if results['audio_files']:
            augment_output_dir = output_dir / "augmented_audio"
            augment_results = processor.batch_augment_audio(
                results['audio_files'][:5],  # 只处理前5个文件作为示例
                augment_output_dir,
                max_workers=2
            )
            
            logger.info(f"音频增强完成: 成功 {len(augment_results['successful'])}, "
                       f"失败 {len(augment_results['failed'])}")
        
        # 7. 分析结果
        analysis = processor.analyze_batch_results(results, output_dir)
        
        # 8. 生成报告
        processor.generate_batch_report(results, analysis, output_dir)
        
        # 9. 输出总结
        logger.info("批量处理完成!")
        logger.info(f"  成功率: {analysis['summary']['success_rate']:.1%}")
        logger.info(f"  总耗时: {analysis['summary']['total_processing_time']:.2f}秒")
        logger.info(f"  输出目录: {output_dir}")
        
    except Exception as e:
        logger.exception(f"批量处理失败: {str(e)}")


if __name__ == "__main__":
    main()