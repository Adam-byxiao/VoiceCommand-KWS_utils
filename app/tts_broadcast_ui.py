#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
TTS播报工具 - Web UI界面
========================

基于Streamlit的TTS播报工具，用于将文本转换为语音输出。
支持多种TTS引擎、语音效果和批量处理功能。
"""

import streamlit as st
import os
import sys
import json
import tempfile
import base64
from pathlib import Path
from typing import List, Dict, Any, Optional
import pandas as pd
import plotly.express as px
from datetime import datetime
import io

# 添加项目根目录到Python路径
project_root = Path(__file__).parent.parent
sys.path.insert(0, str(project_root))

from kws_utils.utils.config_manager import ConfigManager
from kws_utils.data_generator.tts_generator import TTSConfig, TTSGenerator
from kws_utils.utils.logger import setup_logger

# 页面配置（仅作为主脚本运行时设置，避免与主入口重复调用）
if __name__ == "__main__":
    st.set_page_config(
        page_title="TTS播报工具",
        page_icon="📢",
        layout="wide",
        initial_sidebar_state="expanded"
    )

# 自定义CSS样式
st.markdown("""
<style>
.main-header {
    font-size: 2.5rem;
    font-weight: bold;
    color: #2e8b57;
    text-align: center;
    margin-bottom: 2rem;
}
.section-header {
    font-size: 1.5rem;
    font-weight: bold;
    color: #ff6347;
    margin-top: 2rem;
    margin-bottom: 1rem;
}
.text-preview {
    background-color: #f8f9fa;
    border: 1px solid #dee2e6;
    border-radius: 0.375rem;
    padding: 1rem;
    margin: 1rem 0;
    font-family: monospace;
    white-space: pre-wrap;
}
.audio-player {
    margin: 1rem 0;
    padding: 1rem;
    background-color: #e8f5e8;
    border-radius: 0.5rem;
    border: 1px solid #c3e6cb;
}
.success-message {
    background-color: #d4edda;
    border: 1px solid #c3e6cb;
    color: #155724;
    padding: 1rem;
    border-radius: 0.5rem;
    margin: 1rem 0;
}
.error-message {
    background-color: #f8d7da;
    border: 1px solid #f5c6cb;
    color: #721c24;
    padding: 1rem;
    border-radius: 0.5rem;
    margin: 1rem 0;
}
.broadcast-item {
    background-color: #f0f8ff;
    border: 1px solid #b0d4f1;
    border-radius: 0.5rem;
    padding: 1rem;
    margin: 0.5rem 0;
}
</style>
""", unsafe_allow_html=True)

class TTSBroadcastUI:
    """TTS播报工具UI类"""
    
    def __init__(self):
        self.config_manager = ConfigManager()
        self.tts_generator = None
        self.broadcast_queue = []
        self.logger = setup_logger('tts_broadcast_ui')
        
        # 初始化session state
        if 'broadcast_queue' not in st.session_state:
            st.session_state.broadcast_queue = []
        if 'broadcast_history' not in st.session_state:
            st.session_state.broadcast_history = []
        
    def run(self):
        """运行主界面"""
        # 主标题
        st.markdown('<h1 class="main-header">📢 TTS播报工具</h1>', unsafe_allow_html=True)
        
        # 侧边栏配置
        self._render_sidebar()
        
        # 主内容区域
        self._render_main_content()
        
    def _render_sidebar(self):
        """渲染侧边栏配置"""
        st.sidebar.markdown("## ⚙️ TTS配置")
        
        # TTS引擎选择
        tts_engine = st.sidebar.selectbox(
            "TTS引擎",
            ["piper", "system", "coqui"],
            index=0,
            key="tts_engine"
        )
        
        # 语言选择
        language = st.sidebar.selectbox(
            "语言",
            ["zh", "en", "ja", "ko"],
            index=0,
            key="language"
        )
        
        # 说话人配置
        st.sidebar.markdown("### 👤 说话人设置")
        
        if tts_engine == "piper":
            speaker_presets = {
                "标准女声": 0,
                "温柔女声": 10,
                "活泼女声": 20,
                "成熟女声": 30,
                "标准男声": 50,
                "低沉男声": 60,
                "年轻男声": 70,
                "磁性男声": 80
            }
            
            speaker_type = st.sidebar.radio(
                "选择方式",
                ["预设声音", "自定义ID"],
                key="speaker_type"
            )
            
            if speaker_type == "预设声音":
                selected_preset = st.sidebar.selectbox(
                    "声音类型",
                    list(speaker_presets.keys()),
                    key="speaker_preset"
                )
                speaker_id = speaker_presets[selected_preset]
            else:
                speaker_id = st.sidebar.number_input(
                    "说话人ID",
                    min_value=0,
                    max_value=200,
                    value=0,
                    key="speaker_id"
                )
                
            st.session_state.current_speaker = speaker_id
            
        # 音频参数
        st.sidebar.markdown("### 🎵 音频参数")
        
        sample_rate = st.sidebar.selectbox(
            "采样率",
            [16000, 22050, 44100],
            index=1,
            key="sample_rate"
        )
        
        speed = st.sidebar.slider(
            "语速",
            min_value=0.5,
            max_value=2.0,
            value=1.0,
            step=0.1,
            key="speed"
        )
        
        pitch = st.sidebar.slider(
            "音调",
            min_value=0.5,
            max_value=2.0,
            value=1.0,
            step=0.1,
            key="pitch"
        )
        
        volume = st.sidebar.slider(
            "音量",
            min_value=0.0,
            max_value=1.0,
            value=0.8,
            step=0.1,
            key="volume"
        )
        
        # 输出设置
        st.sidebar.markdown("### 📁 输出设置")
        
        output_format = st.sidebar.selectbox(
            "音频格式",
            ["wav", "mp3", "flac"],
            index=0,
            key="output_format"
        )
        
        auto_play = st.sidebar.checkbox(
            "自动播放",
            value=True,
            key="auto_play"
        )
        
        save_files = st.sidebar.checkbox(
            "保存音频文件",
            value=True,
            key="save_files"
        )
        
        # 快速操作
        st.sidebar.markdown("### 🚀 快速操作")
        
        if st.sidebar.button("🔄 重置所有", use_container_width=True):
            self._reset_all()
            
        if st.sidebar.button("📥 导入配置", use_container_width=True):
            self._import_config()
            
        if st.sidebar.button("📤 导出配置", use_container_width=True):
            self._export_config()
            
    def _render_main_content(self):
        """渲染主内容区域"""
        # 标签页
        tab1, tab2, tab3, tab4 = st.tabs(["📝 文本输入", "🎤 单句播报", "📋 批量播报", "📊 播报历史"])
        
        with tab1:
            self._render_text_input()
            
        with tab2:
            self._render_single_broadcast()
            
        with tab3:
            self._render_batch_broadcast()
            
        with tab4:
            self._render_broadcast_history()
            
    def _render_text_input(self):
        """渲染文本输入页面"""
        st.markdown('<h2 class="section-header">📝 文本输入与管理</h2>', unsafe_allow_html=True)
        
        col1, col2 = st.columns([2, 1])
        
        with col1:
            st.markdown("### ✍️ 文本编辑器")
            
            # 文本输入方式选择
            input_method = st.radio(
                "输入方式",
                ["手动输入", "文件上传", "模板选择"],
                horizontal=True,
                key="input_method"
            )
            
            if input_method == "手动输入":
                text_content = st.text_area(
                    "播报文本",
                    value="欢迎使用TTS播报工具！\n请在此输入您要播报的文本内容。\n支持多行文本和中英文混合。",
                    height=300,
                    key="text_content",
                    help="支持多行文本，每行将作为一个播报项目"
                )
                
            elif input_method == "文件上传":
                uploaded_file = st.file_uploader(
                    "上传文本文件",
                    type=['txt', 'md', 'csv'],
                    key="uploaded_text_file"
                )
                
                if uploaded_file:
                    if uploaded_file.type == "text/csv":
                        # CSV文件处理
                        df = pd.read_csv(uploaded_file)
                        st.dataframe(df)
                        
                        if 'text' in df.columns:
                            text_content = '\n'.join(df['text'].astype(str))
                        else:
                            text_content = '\n'.join(df.iloc[:, 0].astype(str))
                    else:
                        # 普通文本文件
                        text_content = uploaded_file.read().decode('utf-8')
                        
                    st.text_area(
                        "文件内容预览",
                        value=text_content,
                        height=200,
                        disabled=True
                    )
                    
                    st.session_state.text_content = text_content
                    
            else:  # 模板选择
                templates = {
                    "系统通知": "系统消息：\n- 会议将在5分钟后开始\n- 请准备相关材料\n- 感谢您的配合",
                    "欢迎词": "尊敬的用户，欢迎使用我们的服务！\n我们将为您提供最优质的体验。\n如有任何问题，请随时联系我们。",
                    "安全提醒": "安全提醒：\n- 请注意保护个人信息\n- 定期更新密码\n- 谨防网络诈骗",
                    "天气播报": "今日天气预报：\n- 气温：15-25摄氏度\n- 天气：多云转晴\n- 风力：3-4级\n- 紫外线指数：中等",
                    "新闻播报": "新闻快讯：\n今日重要新闻包括...\n经济方面...\n科技动态...\n体育赛事..."
                }
                
                selected_template = st.selectbox(
                    "选择模板",
                    list(templates.keys()),
                    key="selected_template"
                )
                
                text_content = st.text_area(
                    "模板内容（可编辑）",
                    value=templates[selected_template],
                    height=200,
                    key="template_content"
                )
                
            # 保存文本内容到session state
            if 'text_content' in locals():
                st.session_state.text_content = text_content
                
        with col2:
            st.markdown("### 📊 文本统计")
            
            if hasattr(st.session_state, 'text_content') and st.session_state.text_content:
                text = st.session_state.text_content
                lines = [line.strip() for line in text.split('\n') if line.strip()]
                
                # 统计信息
                st.metric("总行数", len(lines))
                st.metric("总字符数", len(text))
                st.metric("总字数", len(text.split()))
                
                # 预估播报时间（按每分钟150字计算）
                estimated_time = len(text) / 150
                st.metric("预估时长", f"{estimated_time:.1f}分钟")
                
                # 语言检测
                chinese_chars = sum(1 for char in text if '\u4e00' <= char <= '\u9fff')
                english_chars = sum(1 for char in text if char.isalpha() and ord(char) < 128)
                
                if chinese_chars > english_chars:
                    detected_lang = "中文为主"
                elif english_chars > chinese_chars:
                    detected_lang = "英文为主"
                else:
                    detected_lang = "中英混合"
                    
                st.info(f"检测语言: {detected_lang}")
                
            st.markdown("### 🔧 文本处理")
            
            if st.button("📋 分割为播报项", use_container_width=True):
                self._split_text_to_items()
                
            if st.button("🧹 清理文本", use_container_width=True):
                self._clean_text()
                
            if st.button("🔤 转换大小写", use_container_width=True):
                self._convert_case()
                
    def _render_single_broadcast(self):
        """渲染单句播报页面"""
        st.markdown('<h2 class="section-header">🎤 单句播报</h2>', unsafe_allow_html=True)
        
        col1, col2 = st.columns([3, 1])
        
        with col1:
            # 快速播报输入
            quick_text = st.text_input(
                "快速播报文本",
                placeholder="输入要播报的文本...",
                key="quick_text"
            )
            
            # 播报按钮
            col_a, col_b, col_c = st.columns(3)
            
            with col_a:
                if st.button("🎵 播报", use_container_width=True, type="primary"):
                    if quick_text:
                        self._generate_single_audio(quick_text)
                    else:
                        st.warning("请输入播报文本")
                        
            with col_b:
                if st.button("💾 保存", use_container_width=True):
                    if quick_text:
                        self._save_to_queue(quick_text)
                    else:
                        st.warning("请输入播报文本")
                        
            with col_c:
                if st.button("🔄 清空", use_container_width=True):
                    st.session_state.quick_text = ""
                    st.rerun()
                    
        with col2:
            st.markdown("### 🎛️ 实时调节")
            
            # 实时参数调节
            real_time_speed = st.slider(
                "语速调节",
                min_value=0.5,
                max_value=2.0,
                value=st.session_state.get('speed', 1.0),
                step=0.1,
                key="real_time_speed"
            )
            
            real_time_pitch = st.slider(
                "音调调节",
                min_value=0.5,
                max_value=2.0,
                value=st.session_state.get('pitch', 1.0),
                step=0.1,
                key="real_time_pitch"
            )
            
            real_time_volume = st.slider(
                "音量调节",
                min_value=0.0,
                max_value=1.0,
                value=st.session_state.get('volume', 0.8),
                step=0.1,
                key="real_time_volume"
            )
            
        # 显示生成的音频
        if hasattr(st.session_state, 'current_audio') and st.session_state.current_audio:
            st.markdown('<div class="audio-player">', unsafe_allow_html=True)
            st.markdown("### 🔊 播放音频")
            
            # 显示音频播放器
            st.audio(st.session_state.current_audio, format='audio/wav')
            
            # 音频信息
            col1, col2, col3 = st.columns(3)
            with col1:
                st.info(f"文本: {st.session_state.get('current_text', 'N/A')}")
            with col2:
                st.info(f"说话人: {st.session_state.get('current_speaker', 'N/A')}")
            with col3:
                st.info(f"生成时间: {st.session_state.get('generation_time', 'N/A')}")
                
            st.markdown('</div>', unsafe_allow_html=True)
            
    def _render_batch_broadcast(self):
        """渲染批量播报页面"""
        st.markdown('<h2 class="section-header">📋 批量播报</h2>', unsafe_allow_html=True)
        
        # 播报队列管理
        col1, col2 = st.columns([2, 1])
        
        with col1:
            st.markdown("### 📝 播报队列")
            
            # 从文本内容添加到队列
            if hasattr(st.session_state, 'text_content') and st.session_state.text_content:
                if st.button("➕ 添加全部文本到队列", use_container_width=True):
                    self._add_all_to_queue()
                    
            # 显示当前队列
            if hasattr(st.session_state, 'broadcast_queue') and st.session_state.broadcast_queue:
                st.markdown(f"**队列中有 {len(st.session_state.broadcast_queue)} 个项目**")
                
                # 队列项目列表
                for i, item in enumerate(st.session_state.broadcast_queue):
                    with st.container():
                        st.markdown(f'<div class="broadcast-item">', unsafe_allow_html=True)
                        
                        col_a, col_b, col_c = st.columns([3, 1, 1])
                        
                        with col_a:
                            # 显示文本（截断显示）
                            display_text = item['text'][:50] + "..." if len(item['text']) > 50 else item['text']
                            st.write(f"**{i+1}.** {display_text}")
                            
                        with col_b:
                            if st.button("🎵", key=f"play_{i}", help="播放此项"):
                                self._generate_single_audio(item['text'])
                                
                        with col_c:
                            if st.button("🗑️", key=f"delete_{i}", help="删除此项"):
                                self._remove_from_queue(i)
                                st.rerun()
                                
                        st.markdown('</div>', unsafe_allow_html=True)
                        
            else:
                st.info("播报队列为空，请添加播报项目")
                
        with col2:
            st.markdown("### 🎛️ 批量设置")
            
            # 批量播报设置
            batch_speaker = st.selectbox(
                "批量说话人",
                ["使用当前设置", "随机选择", "轮换使用"],
                key="batch_speaker_mode"
            )
            
            if batch_speaker == "轮换使用":
                speaker_list = st.text_input(
                    "说话人ID列表（逗号分隔）",
                    value="0,10,20,50,60",
                    key="speaker_list"
                )
                
            batch_delay = st.slider(
                "播报间隔（秒）",
                min_value=0.0,
                max_value=5.0,
                value=1.0,
                step=0.1,
                key="batch_delay"
            )
            
            auto_save_batch = st.checkbox(
                "自动保存所有音频",
                value=True,
                key="auto_save_batch"
            )
            
            # 批量操作按钮
            st.markdown("### 🚀 批量操作")
            
            if st.button("▶️ 开始批量播报", use_container_width=True, type="primary"):
                self._start_batch_broadcast()
                
            if st.button("⏹️ 停止播报", use_container_width=True):
                self._stop_batch_broadcast()
                
            if st.button("🗑️ 清空队列", use_container_width=True):
                self._clear_queue()
                
            if st.button("📥 导入队列", use_container_width=True):
                self._import_queue()
                
            if st.button("📤 导出队列", use_container_width=True):
                self._export_queue()
                
    def _render_broadcast_history(self):
        """渲染播报历史页面"""
        st.markdown('<h2 class="section-header">📊 播报历史</h2>', unsafe_allow_html=True)
        
        # 历史统计
        if hasattr(st.session_state, 'broadcast_history') and st.session_state.broadcast_history:
            history = st.session_state.broadcast_history
            
            # 统计信息
            col1, col2, col3, col4 = st.columns(4)
            
            with col1:
                st.metric("总播报次数", len(history))
                
            with col2:
                total_chars = sum(len(item.get('text', '')) for item in history)
                st.metric("总字符数", total_chars)
                
            with col3:
                success_count = sum(1 for item in history if item.get('success', False))
                success_rate = (success_count / len(history)) * 100 if history else 0
                st.metric("成功率", f"{success_rate:.1f}%")
                
            with col4:
                avg_duration = sum(item.get('duration', 0) for item in history) / len(history) if history else 0
                st.metric("平均时长", f"{avg_duration:.1f}秒")
                
            # 历史记录表格
            st.markdown("### 📋 历史记录")
            
            # 转换为DataFrame
            df_data = []
            for i, item in enumerate(history):
                df_data.append({
                    '序号': i + 1,
                    '时间': item.get('timestamp', 'N/A'),
                    '文本': item.get('text', '')[:30] + '...' if len(item.get('text', '')) > 30 else item.get('text', ''),
                    '说话人': item.get('speaker', 'N/A'),
                    '时长': f"{item.get('duration', 0):.1f}s",
                    '状态': '✅' if item.get('success', False) else '❌'
                })
                
            df = pd.DataFrame(df_data)
            st.dataframe(df, use_container_width=True)
            
            # 导出历史记录
            col1, col2, col3 = st.columns(3)
            
            with col1:
                if st.button("📤 导出CSV", use_container_width=True):
                    self._export_history_csv(df)
                    
            with col2:
                if st.button("📊 生成报告", use_container_width=True):
                    self._generate_report()
                    
            with col3:
                if st.button("🗑️ 清空历史", use_container_width=True):
                    self._clear_history()
                    
        else:
            st.info("暂无播报历史记录")
            
    def _generate_single_audio(self, text: str):
        """生成单个音频"""
        try:
            # 显示进度
            with st.spinner("正在生成音频..."):
                start_time = datetime.now()
                
                # 创建TTS配置
                tts_config = self._create_tts_config()
                
                # 初始化TTS生成器
                if self.tts_generator is None or self._config_changed():
                    self.tts_generator = TTSGenerator(tts_config)
                    
                # 生成音频
                audio_data, sample_rate = self.tts_generator.synthesize(text)
                
                # 转换为字节数据用于播放
                import soundfile as sf
                import io
                
                audio_buffer = io.BytesIO()
                sf.write(audio_buffer, audio_data, sample_rate, format='WAV')
                audio_bytes = audio_buffer.getvalue()
                
                # 计算生成时间
                generation_time = (datetime.now() - start_time).total_seconds()
                
                # 保存到session state
                st.session_state.current_audio = audio_bytes
                st.session_state.current_text = text
                st.session_state.current_speaker = st.session_state.get('current_speaker', 0)
                st.session_state.generation_time = datetime.now().strftime('%H:%M:%S')
                
                # 如果需要保存文件
                if st.session_state.get('save_files', True):
                    self._save_audio_file(audio_bytes, text)
                    
                # 添加到历史记录
                self._add_to_history(text, True, generation_time)
                
                st.success(f"音频生成成功！耗时: {generation_time:.2f}秒")
                
                # 自动播放
                if st.session_state.get('auto_play', True):
                    st.audio(audio_bytes, format='audio/wav')
                
        except Exception as e:
            self.logger.error(f"音频生成失败: {str(e)}")
            st.error(f"音频生成失败: {str(e)}")
            self._add_to_history(text, False, 0)
            
    def _add_to_history(self, text: str, success: bool, duration: float):
        """添加到历史记录"""
        if not hasattr(st.session_state, 'broadcast_history'):
            st.session_state.broadcast_history = []
            
        history_item = {
            'timestamp': datetime.now().strftime('%Y-%m-%d %H:%M:%S'),
            'text': text,
            'speaker': st.session_state.get('current_speaker', 0),
            'success': success,
            'duration': duration
        }
        
        st.session_state.broadcast_history.append(history_item)
        
    def _split_text_to_items(self):
        """分割文本为播报项目"""
        if hasattr(st.session_state, 'text_content') and st.session_state.text_content:
            lines = [line.strip() for line in st.session_state.text_content.split('\n') if line.strip()]
            
            if not hasattr(st.session_state, 'broadcast_queue'):
                st.session_state.broadcast_queue = []
                
            for line in lines:
                st.session_state.broadcast_queue.append({
                    'text': line,
                    'speaker': st.session_state.get('current_speaker', 0),
                    'timestamp': datetime.now().isoformat()
                })
                
            st.success(f"已添加 {len(lines)} 个播报项目到队列")
            st.rerun()
            
    def _save_to_queue(self, text: str):
        """保存到播报队列"""
        if not hasattr(st.session_state, 'broadcast_queue'):
            st.session_state.broadcast_queue = []
            
        st.session_state.broadcast_queue.append({
            'text': text,
            'speaker': st.session_state.get('current_speaker', 0),
            'timestamp': datetime.now().isoformat()
        })
        
        st.success("已添加到播报队列")
        
    def _add_all_to_queue(self):
        """添加所有文本到队列"""
        self._split_text_to_items()
        
    def _remove_from_queue(self, index: int):
        """从队列中移除项目"""
        if hasattr(st.session_state, 'broadcast_queue') and 0 <= index < len(st.session_state.broadcast_queue):
            st.session_state.broadcast_queue.pop(index)
            
    def _clear_queue(self):
        """清空播报队列"""
        st.session_state.broadcast_queue = []
        st.success("播报队列已清空")
        st.rerun()
        
    def _start_batch_broadcast(self):
        """开始批量播报"""
        if not hasattr(st.session_state, 'broadcast_queue') or not st.session_state.broadcast_queue:
            st.warning("播报队列为空")
            return
            
        # 显示批量播报进度
        progress_bar = st.progress(0)
        status_text = st.empty()
        
        total_items = len(st.session_state.broadcast_queue)
        success_count = 0
        failed_items = []
        
        # 批量播报设置
        batch_speaker_mode = st.session_state.get('batch_speaker_mode', '使用当前设置')
        speaker_list = []
        
        if batch_speaker_mode == '轮换使用':
            speaker_str = st.session_state.get('speaker_list', '0,10,20,50,60')
            try:
                speaker_list = [int(x.strip()) for x in speaker_str.split(',')]
            except:
                speaker_list = [0]
                
        try:
            for i, item in enumerate(st.session_state.broadcast_queue):
                status_text.text(f"正在播报第 {i+1}/{total_items} 项: {item['text'][:30]}...")
                
                # 设置说话人
                if batch_speaker_mode == '随机选择':
                    import random
                    st.session_state.current_speaker = random.randint(0, 100)
                elif batch_speaker_mode == '轮换使用' and speaker_list:
                    st.session_state.current_speaker = speaker_list[i % len(speaker_list)]
                else:
                    st.session_state.current_speaker = item.get('speaker', st.session_state.get('current_speaker', 0))
                
                try:
                    # 生成音频（不自动播放）
                    original_auto_play = st.session_state.get('auto_play', True)
                    st.session_state.auto_play = False
                    
                    self._generate_single_audio(item['text'])
                    success_count += 1
                    
                    # 恢复自动播放设置
                    st.session_state.auto_play = original_auto_play
                    
                except Exception as e:
                    failed_items.append({'index': i+1, 'text': item['text'][:30], 'error': str(e)})
                    self.logger.error(f"批量播报第{i+1}项失败: {str(e)}")
                
                # 更新进度
                progress_bar.progress((i + 1) / total_items)
                
                # 延迟
                import time
                time.sleep(st.session_state.get('batch_delay', 1.0))
                
        except Exception as e:
            st.error(f"批量播报过程中发生错误: {str(e)}")
            
        # 显示结果
        status_text.text("批量播报完成！")
        
        if success_count == total_items:
            st.success(f"✅ 批量播报完成！成功播报 {success_count}/{total_items} 个项目")
        else:
            st.warning(f"⚠️ 批量播报完成！成功播报 {success_count}/{total_items} 个项目")
            
            if failed_items:
                st.error("以下项目播报失败:")
                for item in failed_items:
                    st.write(f"- 第{item['index']}项: {item['text']} (错误: {item['error']})")
                    
        # 清空队列选项
        if st.button("🗑️ 清空已播报队列", key="clear_after_batch"):
            self._clear_queue()
        
    def _stop_batch_broadcast(self):
        """停止批量播报"""
        st.info("播报已停止")
        
    def _clean_text(self):
        """清理文本"""
        if hasattr(st.session_state, 'text_content'):
            # 移除多余空行和空格
            lines = [line.strip() for line in st.session_state.text_content.split('\n')]
            cleaned_lines = [line for line in lines if line]
            st.session_state.text_content = '\n'.join(cleaned_lines)
            st.success("文本已清理")
            st.rerun()
            
    def _convert_case(self):
        """转换大小写"""
        if hasattr(st.session_state, 'text_content'):
            # 简单的大小写转换示例
            st.session_state.text_content = st.session_state.text_content.title()
            st.success("已转换为标题格式")
            st.rerun()
            
    def _reset_all(self):
        """重置所有设置"""
        # 清除相关的session state
        keys_to_clear = ['text_content', 'broadcast_queue', 'current_audio', 'broadcast_history']
        for key in keys_to_clear:
            if key in st.session_state:
                del st.session_state[key]
        st.success("所有设置已重置")
        st.rerun()
        
    def _import_config(self):
        """导入配置"""
        st.info("配置导入功能开发中...")
        
    def _export_config(self):
        """导出配置"""
        st.info("配置导出功能开发中...")
        
    def _import_queue(self):
        """导入队列"""
        st.info("队列导入功能开发中...")
        
    def _export_queue(self):
        """导出队列"""
        st.info("队列导出功能开发中...")
        
    def _export_history_csv(self, df: pd.DataFrame):
        """导出历史记录为CSV"""
        csv = df.to_csv(index=False)
        st.download_button(
            label="下载CSV文件",
            data=csv,
            file_name=f"broadcast_history_{datetime.now().strftime('%Y%m%d_%H%M%S')}.csv",
            mime="text/csv"
        )
        
    def _generate_report(self):
        """生成播报报告"""
        st.info("报告生成功能开发中...")
        
    def _clear_history(self):
        """清空历史记录"""
        st.session_state.broadcast_history = []
        st.success("历史记录已清空")
        st.rerun()
        
    def _create_tts_config(self) -> TTSConfig:
        """创建TTS配置"""
        tts_config = TTSConfig(
            engine=st.session_state.get('tts_engine', 'piper'),
            language=st.session_state.get('language', 'zh'),
            output_sample_rate=st.session_state.get('sample_rate', 22050),
            speed=st.session_state.get('real_time_speed', st.session_state.get('speed', 1.0)),
            pitch=st.session_state.get('real_time_pitch', st.session_state.get('pitch', 1.0)),
            volume=st.session_state.get('real_time_volume', st.session_state.get('volume', 0.8))
        )
        
        # 设置引擎特定配置
        if tts_config.engine == 'piper':
            tts_config.piper.speaker_id = st.session_state.get('current_speaker', 0)
            tts_config.piper.model_path = st.session_state.get('model_path', '')
            tts_config.piper.config_path = st.session_state.get('config_path', '')
        
        return tts_config
        
    def _config_changed(self) -> bool:
        """检测配置是否发生变化"""
        current_config = {
            'engine': st.session_state.get('tts_engine', 'piper'),
            'language': st.session_state.get('language', 'zh'),
            'speaker_id': st.session_state.get('current_speaker', 0),
            'sample_rate': st.session_state.get('sample_rate', 22050),
            'speed': st.session_state.get('real_time_speed', st.session_state.get('speed', 1.0)),
            'pitch': st.session_state.get('real_time_pitch', st.session_state.get('pitch', 1.0)),
            'volume': st.session_state.get('real_time_volume', st.session_state.get('volume', 0.8))
        }
        
        if not hasattr(st.session_state, 'last_tts_config'):
            st.session_state.last_tts_config = current_config
            return True
            
        if st.session_state.last_tts_config != current_config:
            st.session_state.last_tts_config = current_config
            return True
            
        return False
        
    def _save_audio_file(self, audio_bytes: bytes, text: str):
        """保存音频文件"""
        try:
            # 创建输出目录
            output_dir = Path("output/tts_broadcast")
            output_dir.mkdir(parents=True, exist_ok=True)
            
            # 生成文件名（使用时间戳和文本摘要）
            timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
            text_summary = ''.join(c for c in text[:20] if c.isalnum() or c in ' -_').strip()
            text_summary = text_summary.replace(' ', '_')
            
            audio_format = st.session_state.get('output_format', 'wav')
            filename = f"{timestamp}_{text_summary}.{audio_format}"
            filepath = output_dir / filename
            
            # 保存文件
            with open(filepath, 'wb') as f:
                f.write(audio_bytes)
                
            self.logger.info(f"音频文件已保存: {filepath}")
            
        except Exception as e:
            self.logger.error(f"保存音频文件失败: {str(e)}")
            st.warning(f"保存音频文件失败: {str(e)}")

def main():
    """主函数"""
    ui = TTSBroadcastUI()
    ui.run()

if __name__ == "__main__":
    main()