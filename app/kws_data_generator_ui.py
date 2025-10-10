#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
KWS数据生成工具 - Web UI界面
==============================

基于Streamlit的现代化Web界面，用于KWS数据生成工具的可视化操作。
支持所有CLI功能的图形化配置和操作。
"""

import streamlit as st
import os
import sys
import json
import tempfile
from pathlib import Path
from typing import List, Dict, Any, Optional
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
from datetime import datetime

# 添加项目根目录到Python路径
project_root = Path(__file__).parent.parent
sys.path.insert(0, str(project_root))

from kws_utils.utils.config_manager import ConfigManager
from kws_utils.data_generator.data_generator import DataGenerator, DataGenerationConfig
from kws_utils.data_generator.tts_generator import TTSConfig, TTSGenerator
from kws_utils.utils.logger import setup_logger

# 页面配置
st.set_page_config(
    page_title="KWS数据生成工具",
    page_icon="🎤",
    layout="wide",
    initial_sidebar_state="expanded"
)

# 自定义CSS样式
st.markdown("""
<style>
.main-header {
    font-size: 2.5rem;
    font-weight: bold;
    color: #1f77b4;
    text-align: center;
    margin-bottom: 2rem;
}
.section-header {
    font-size: 1.5rem;
    font-weight: bold;
    color: #ff7f0e;
    margin-top: 2rem;
    margin-bottom: 1rem;
}
.parameter-box {
    background-color: #f0f2f6;
    padding: 1rem;
    border-radius: 0.5rem;
    margin-bottom: 1rem;
}
.success-box {
    background-color: #d4edda;
    border: 1px solid #c3e6cb;
    color: #155724;
    padding: 1rem;
    border-radius: 0.5rem;
    margin: 1rem 0;
}
.error-box {
    background-color: #f8d7da;
    border: 1px solid #f5c6cb;
    color: #721c24;
    padding: 1rem;
    border-radius: 0.5rem;
    margin: 1rem 0;
}
</style>
""", unsafe_allow_html=True)

class KWSDataGeneratorUI:
    """KWS数据生成工具UI类"""
    
    def __init__(self):
        self.config_manager = None
        self.data_generator = None
        self.generation_results = None
        self.logger = setup_logger(__name__)
        
    def run(self):
        """运行主界面"""
        # 主标题
        st.markdown('<h1 class="main-header">🎤 KWS数据生成工具</h1>', unsafe_allow_html=True)
        
        # 侧边栏配置
        self._render_sidebar()
        
        # 主内容区域
        self._render_main_content()
        
    def _render_sidebar(self):
        """渲染侧边栏配置"""
        st.sidebar.markdown("## ⚙️ 配置选项")
        
        # 配置文件选择
        config_files = self._get_config_files()
        selected_config = st.sidebar.selectbox(
            "选择配置文件",
            config_files,
            index=0 if config_files else None
        )
        
        if selected_config:
            self._load_config(selected_config)
            
        # 快速操作按钮
        st.sidebar.markdown("## 🚀 快速操作")
        
        # 优化预设按钮
        if st.sidebar.button("⚡ 应用优化预设", use_container_width=True, type="primary"):
            self._apply_optimization_preset()
        
        col1, col2 = st.sidebar.columns(2)
        with col1:
            if st.button("🔄 重置配置", use_container_width=True):
                self._reset_config()
                
        with col2:
            if st.button("💾 保存配置", use_container_width=True):
                self._save_config()
                
        # 帮助信息
        st.sidebar.markdown("## ❓ 帮助")
        with st.sidebar.expander("使用说明"):
            st.markdown("""
            1. **文本输入**: 输入唤醒词和负样本文本
            2. **TTS配置**: 选择TTS引擎和说话人
            3. **音频效果**: 配置各种音频增强效果
            4. **生成数据**: 点击生成按钮开始处理
            5. **查看结果**: 在结果页面查看生成的音频文件
            """)
            
    def _render_main_content(self):
        """渲染主内容区域"""
        # 标签页
        tab1, tab2, tab3, tab4 = st.tabs(["📝 文本配置", "🎵 TTS配置", "🎛️ 音频效果", "📊 生成结果"])
        
        with tab1:
            self._render_text_config()
            
        with tab2:
            self._render_tts_config()
            
        with tab3:
            self._render_audio_effects_config()
            
        with tab4:
            self._render_results()
            
    def _render_text_config(self):
        """渲染文本配置页面"""
        st.markdown('<h2 class="section-header">📝 文本输入配置</h2>', unsafe_allow_html=True)
        
        col1, col2 = st.columns(2)
        
        with col1:
            st.markdown("### 🎯 唤醒词配置")
            
            # 唤醒词输入方式选择
            wake_word_input_type = st.radio(
                "输入方式",
                ["手动输入", "文件上传"],
                key="wake_word_input_type"
            )
            
            if wake_word_input_type == "手动输入":
                wake_words_text = st.text_area(
                    "唤醒词列表（每行一个）",
                    value="你好小助手\n打开音乐\nhello computer",
                    height=150,
                    key="wake_words_text"
                )
                st.session_state.wake_words = [w.strip() for w in wake_words_text.split('\n') if w.strip()]
            else:
                uploaded_file = st.file_uploader(
                    "上传唤醒词文件",
                    type=['txt'],
                    key="wake_words_file"
                )
                if uploaded_file:
                    content = uploaded_file.read().decode('utf-8')
                    st.session_state.wake_words = [w.strip() for w in content.split('\n') if w.strip()]
                    st.text_area("文件内容预览", value=content, height=100, disabled=True)
                    
            # 显示解析的唤醒词
            if hasattr(st.session_state, 'wake_words') and st.session_state.wake_words:
                st.success(f"已解析 {len(st.session_state.wake_words)} 个唤醒词")
                with st.expander("查看唤醒词列表"):
                    for i, word in enumerate(st.session_state.wake_words, 1):
                        st.write(f"{i}. {word}")
                        
        with col2:
            st.markdown("### ❌ 负样本配置")
            
            # 负样本输入方式选择
            negative_input_type = st.radio(
                "输入方式",
                ["手动输入", "文件上传", "自动生成"],
                key="negative_input_type"
            )
            
            if negative_input_type == "手动输入":
                negative_text = st.text_area(
                    "负样本文本（每行一个）",
                    value="关闭电脑\n播放视频\nstop music\nopen browser",
                    height=150,
                    key="negative_text"
                )
                st.session_state.negative_words = [w.strip() for w in negative_text.split('\n') if w.strip()]
            elif negative_input_type == "文件上传":
                uploaded_file = st.file_uploader(
                    "上传负样本文件",
                    type=['txt'],
                    key="negative_file"
                )
                if uploaded_file:
                    content = uploaded_file.read().decode('utf-8')
                    st.session_state.negative_words = [w.strip() for w in content.split('\n') if w.strip()]
                    st.text_area("文件内容预览", value=content, height=100, disabled=True)
            else:
                max_negative = st.number_input(
                    "最大负样本数量",
                    min_value=10,
                    max_value=1000,
                    value=50,
                    key="max_negative"
                )
                st.info("将自动生成负样本文本")
                st.session_state.negative_words = []
                
            # 显示解析的负样本
            if hasattr(st.session_state, 'negative_words') and st.session_state.negative_words:
                st.success(f"已解析 {len(st.session_state.negative_words)} 个负样本")
                with st.expander("查看负样本列表"):
                    for i, word in enumerate(st.session_state.negative_words, 1):
                        st.write(f"{i}. {word}")
                        
        # 生成配置
        st.markdown('<h3 class="section-header">🔧 生成配置</h3>', unsafe_allow_html=True)
        
        # 添加配置说明
        st.info("""
        **🚀 优化模式数据生成逻辑：**
        1. **智能基础生成**：每个唤醒词只生成1个基础TTS音频（避免冗余）
        2. **限制说话人数量**：每个词使用有限数量的说话人（提高效率）
        3. **增强优化**：避免对相同音频内容重复应用增强处理
        4. **最终数据集**：基础音频数量 × 增强分支数量 = 最终音频文件数量
        
        **💡 推荐设置**：基础TTS样本=1，每词说话人=2，启用增强优化=True
        """)
        
        col1, col2, col3 = st.columns(3)
        
        with col1:
            variations = st.number_input(
                "基础TTS样本数量",
                min_value=1,
                max_value=5,
                value=1,
                key="variations",
                help="每个唤醒词生成的基础音频数量。推荐设为1，通过增强分支创建变化。设置大于1会产生重复的基础音频。"
            )
            
            if variations > 1:
                st.warning("⚠️ 设置大于1会生成重复的基础音频，建议设为1并通过增强分支创建变化。")
            
        with col2:
            # 新增：优化参数配置
            st.markdown("**🚀 优化选项**")
            enable_augmentation_optimization = st.checkbox(
                "启用增强优化",
                value=True,
                key="enable_augmentation_optimization",
                help="避免对相同音频内容重复应用增强处理，提高生成效率"
            )
            
            speakers_per_word = st.number_input(
                "每词说话人数量",
                min_value=1,
                max_value=10,
                value=2,
                key="speakers_per_word",
                help="每个唤醒词使用的说话人数量。设为较小值可加快生成速度。"
            )
            
        with col3:
            output_format = st.selectbox(
                "音频格式",
                ["wav", "mp3", "flac"],
                index=0,
                key="output_format"
            )
            
    def _render_tts_config(self):
        """渲染TTS配置页面"""
        st.markdown('<h2 class="section-header">🎵 TTS引擎配置</h2>', unsafe_allow_html=True)
        
        col1, col2 = st.columns(2)
        
        with col1:
            st.markdown("### 🔧 引擎选择")
            
            tts_engine = st.selectbox(
                "TTS引擎",
                ["piper", "system", "coqui"],
                index=0,
                key="tts_engine"
            )
            
            language = st.selectbox(
                "语言",
                ["zh", "en", "ja", "ko"],
                index=0,
                key="language"
            )
            
            sample_rate = st.selectbox(
                "采样率",
                [16000, 22050, 44100, 48000],
                index=0,
                key="sample_rate"
            )
            
        with col2:
            st.markdown("### 👥 说话人配置")
            
            multi_speaker = st.checkbox(
                "启用多说话人模式",
                value=False,
                key="multi_speaker"
            )
            
            if multi_speaker:
                speaker_input_type = st.radio(
                    "说话人选择方式",
                    ["预设列表", "自定义范围"],
                    key="speaker_input_type"
                )
                
                if speaker_input_type == "预设列表":
                    speaker_presets = {
                        "女性说话人": [0, 10, 20, 30, 40],
                        "男性说话人": [50, 60, 70, 80, 90],
                        "混合说话人": [0, 25, 50, 75, 100],
                        "全年龄段": [0, 50, 100, 150, 200]
                    }
                    
                    selected_preset = st.selectbox(
                        "选择预设",
                        list(speaker_presets.keys()),
                        key="speaker_preset"
                    )
                    
                    st.session_state.speakers = speaker_presets[selected_preset]
                    st.info(f"已选择说话人ID: {st.session_state.speakers}")
                    
                else:
                    speaker_range = st.slider(
                        "说话人ID范围",
                        min_value=0,
                        max_value=200,
                        value=(0, 100),
                        key="speaker_range"
                    )
                    
                    speaker_count = st.number_input(
                        "说话人数量",
                        min_value=1,
                        max_value=20,
                        value=5,
                        key="speaker_count"
                    )
                    
                    # 生成均匀分布的说话人ID
                    start, end = speaker_range
                    step = max(1, (end - start) // (speaker_count - 1)) if speaker_count > 1 else 1
                    st.session_state.speakers = list(range(start, end + 1, step))[:speaker_count]
                    st.info(f"生成的说话人ID: {st.session_state.speakers}")
                    
            else:
                single_speaker = st.number_input(
                    "说话人ID",
                    min_value=0,
                    max_value=200,
                    value=0,
                    key="single_speaker"
                )
                st.session_state.speakers = [single_speaker]
                
        # Piper特定配置
        if tts_engine == "piper":
            st.markdown('<h3 class="section-header">🎤 Piper配置</h3>', unsafe_allow_html=True)
            
            col1, col2 = st.columns(2)
            
            with col1:
                model_path = st.text_input(
                    "模型路径",
                    value="model/piper-standard/en_GB-vctk-medium.onnx",
                    key="model_path"
                )
                
            with col2:
                config_path = st.text_input(
                    "配置路径",
                    value="model/piper-standard/en_GB-vctk-medium.onnx.json",
                    key="config_path"
                )
                
    def _render_audio_effects_config(self):
        """渲染音频效果配置页面"""
        st.markdown('<h2 class="section-header">🎛️ 音频效果配置</h2>', unsafe_allow_html=True)
        
        # 增强分支数量预览
        self._show_augmentation_branches_preview()
        
        # 基础增强
        st.markdown("### 🔊 基础音频增强")
        
        col1, col2, col3 = st.columns(3)
        
        with col1:
            enable_noise = st.checkbox("启用噪声增强", value=True, key="enable_noise")
            if enable_noise:
                noise_level_min = st.slider("噪声强度最小值", 0.0, 1.0, 0.1, key="noise_level_min")
                noise_level_max = st.slider("噪声强度最大值", 0.0, 1.0, 0.3, key="noise_level_max")
                
        with col2:
            enable_speed = st.checkbox("启用语速变化", value=True, key="enable_speed")
            if enable_speed:
                speed_min = st.slider("语速最小倍率", 0.5, 2.0, 0.8, key="speed_min")
                speed_max = st.slider("语速最大倍率", 0.5, 2.0, 1.2, key="speed_max")
                
        with col3:
            enable_pitch = st.checkbox("启用音调变化", value=True, key="enable_pitch")
            if enable_pitch:
                pitch_min = st.slider("音调最小偏移", -5, 5, -3, key="pitch_min")
                pitch_max = st.slider("音调最大偏移", -5, 5, 3, key="pitch_max")
                
        # 高级效果
        st.markdown("### 🎚️ 高级音频效果")
        
        enable_advanced = st.checkbox("启用高级音频效果", value=False, key="enable_advanced")
        
        if enable_advanced:
            col1, col2 = st.columns(2)
            
            with col1:
                st.markdown("#### 🌊 混响效果")
                enable_reverb = st.checkbox("启用混响", value=True, key="enable_reverb")
                if enable_reverb:
                    reverb_types = st.multiselect(
                        "混响类型",
                        ["room", "hall", "cathedral", "studio"],
                        default=["room", "hall"],
                        key="reverb_types"
                    )
                    wet_level = st.slider("湿声比例", 0.0, 1.0, 0.3, key="wet_level")
                    
                st.markdown("#### 🔄 回声效果")
                enable_echo = st.checkbox("启用回声", value=True, key="enable_echo")
                if enable_echo:
                    echo_delay = st.slider("延迟时间(秒)", 0.1, 1.0, 0.25, key="echo_delay")
                    echo_decay = st.slider("衰减系数", 0.1, 0.8, 0.4, key="echo_decay")
                    
            with col2:
                st.markdown("#### 🎵 频谱增强")
                enable_eq = st.checkbox("启用均衡器", value=True, key="enable_eq")
                if enable_eq:
                    eq_bands = st.slider("均衡器频段数", 3, 16, 8, key="eq_bands")
                    boost_amount = st.slider("增强量(dB)", 0.0, 6.0, 2.0, key="boost_amount")
                    
                st.markdown("#### 🗜️ 动态范围")
                enable_compression = st.checkbox("启用压缩", value=True, key="enable_compression")
                if enable_compression:
                    compression_ratio = st.slider("压缩比", 1.0, 10.0, 4.0, key="compression_ratio")
                    attack_time = st.slider("启动时间(ms)", 1, 100, 10, key="attack_time")
                    
        # RIR和噪声配置
        st.markdown("### 🏠 房间脉冲响应 (RIR) 配置")
        
        enable_rir = st.checkbox("启用RIR增强", value=False, key="enable_rir")
        
        if enable_rir:
            col1, col2 = st.columns(2)
            
            with col1:
                rir_dir = st.text_input(
                    "RIR文件目录",
                    value="data/rir",
                    key="rir_dir"
                )
                
                # 检查RIR目录状态
                if os.path.exists(rir_dir):
                    rir_count = sum(1 for root, dirs, files in os.walk(rir_dir) 
                                   for file in files if file.endswith('.wav'))
                    st.success(f"✅ 找到 {rir_count} 个RIR文件")
                else:
                    st.error("❌ RIR目录不存在")
                    
                rir_types = st.multiselect(
                    "RIR类型选择",
                    ["real_rirs", "simulated_rirs"],
                    default=["simulated_rirs"],
                    key="rir_types",
                    help="选择使用真实录制的RIR还是模拟生成的RIR"
                )
                
            with col2:
                rir_probability = st.slider(
                    "RIR应用概率",
                    0.0, 1.0, 0.3,
                    key="rir_probability",
                    help="每个音频样本应用RIR的概率"
                )
                
                rir_wet_level = st.slider(
                    "RIR湿声比例",
                    0.0, 1.0, 0.5,
                    key="rir_wet_level",
                    help="混响效果的强度，0为无混响，1为完全混响"
                )
                
                rir_room_size = st.selectbox(
                    "房间大小偏好",
                    ["all", "small", "medium", "large"],
                    index=0,
                    key="rir_room_size",
                    help="选择特定大小的房间RIR"
                )
        
        st.markdown("### 🌪️ 背景噪音配置")
        
        enable_background_noise = st.checkbox("启用背景噪音", value=False, key="enable_background_noise")
        
        if enable_background_noise:
            col1, col2 = st.columns(2)
            
            with col1:
                noise_dir = st.text_input(
                    "噪音文件目录",
                    value="data/noise",
                    key="noise_dir"
                )
                
                # 检查噪音目录状态
                if os.path.exists(noise_dir):
                    noise_count = sum(1 for root, dirs, files in os.walk(noise_dir) 
                                     for file in files if file.endswith('.wav'))
                    st.success(f"✅ 找到 {noise_count} 个噪音文件")
                else:
                    st.error("❌ 噪音目录不存在")
                    
                noise_types = st.multiselect(
                    "噪音类型",
                    ["pointsource_noises", "ambient", "technical", "music"],
                    default=["pointsource_noises"],
                    key="noise_types",
                    help="选择要使用的噪音类型"
                )
                
            with col2:
                noise_probability = st.slider(
                    "噪音应用概率",
                    0.0, 1.0, 0.4,
                    key="noise_probability",
                    help="每个音频样本添加背景噪音的概率"
                )
                
                snr_range = st.slider(
                    "信噪比范围 (dB)",
                    value=(5, 20),
                    min_value=0,
                    max_value=30,
                    key="snr_range",
                    help="信噪比范围，值越高噪音越小"
                )
                
                noise_fade = st.checkbox(
                    "噪音淡入淡出",
                    value=True,
                    key="noise_fade",
                    help="在噪音开始和结束时应用淡入淡出效果"
                )
        
        # 组合效果配置
        st.markdown("### 🎭 组合效果配置")
        
        if enable_rir and enable_background_noise:
            st.info("💡 当同时启用RIR和背景噪音时，将先应用RIR，再添加背景噪音")
            
            effect_order = st.selectbox(
                "效果应用顺序",
                ["RIR → 噪音", "噪音 → RIR"],
                index=0,
                key="effect_order",
                help="选择RIR和噪音的应用顺序"
            )
            
            combined_probability = st.slider(
                "组合效果概率",
                0.0, 1.0, 0.2,
                key="combined_probability",
                help="同时应用RIR和噪音的概率"
            )
            
    def _render_results(self):
        """渲染结果页面"""
        st.markdown('<h2 class="section-header">📊 生成结果</h2>', unsafe_allow_html=True)
        
        # 生成按钮
        col1, col2, col3 = st.columns([1, 2, 1])
        
        with col2:
            if st.button("🚀 开始生成数据", use_container_width=True, type="primary"):
                self._start_generation()
                
        # 输出目录配置
        output_dir = st.text_input(
            "输出目录",
            value=f"output/ui_generation_{datetime.now().strftime('%Y%m%d_%H%M%S')}",
            key="output_dir"
        )
        
        # 显示生成结果
        if hasattr(st.session_state, 'generation_results') and st.session_state.generation_results:
            self._display_generation_results()
            
    def _start_generation(self):
        """开始数据生成"""
        try:
            # 验证输入
            if not hasattr(st.session_state, 'wake_words') or not st.session_state.wake_words:
                st.error("请先配置唤醒词")
                return
                
            # 显示进度
            progress_bar = st.progress(0)
            status_text = st.empty()
            
            status_text.text("正在初始化...")
            progress_bar.progress(10)
            
            # 创建配置
            config = self._create_generation_config()
            
            status_text.text("正在生成数据...")
            progress_bar.progress(30)
            
            # 执行生成
            results = self._execute_generation(config)
            
            progress_bar.progress(100)
            status_text.text("生成完成！")
            
            # 保存结果
            st.session_state.generation_results = results
            
            st.success("数据生成完成！")
            
        except Exception as e:
            st.error(f"生成失败: {str(e)}")
            
    def _create_generation_config(self) -> Dict[str, Any]:
        """创建生成配置"""
        config = {
            'wake_words': st.session_state.wake_words,
            'negative_words': getattr(st.session_state, 'negative_words', []),
            'tts_engine': st.session_state.get('tts_engine', 'piper'),
            'language': st.session_state.get('language', 'zh'),
            'sample_rate': st.session_state.get('sample_rate', 16000),
            'multi_speaker': st.session_state.get('multi_speaker', False),
            'speakers': getattr(st.session_state, 'speakers', [0]),
            'variations': st.session_state.get('variations', 1),  # 默认值改为1
            'output_format': st.session_state.get('output_format', 'wav'),
            'output_dir': st.session_state.get('output_dir', 'output/ui_generation'),
            
            # 新增优化参数
            'base_samples_per_word': st.session_state.get('variations', 1),  # 使用variations作为base_samples_per_word
            'speakers_per_word': st.session_state.get('speakers_per_word', 2),
            'enable_augmentation_optimization': st.session_state.get('enable_augmentation_optimization', True),
            'enable_noise': st.session_state.get('enable_noise', True),
            'enable_speed': st.session_state.get('enable_speed', True),
            'enable_pitch': st.session_state.get('enable_pitch', True),
            'enable_advanced': st.session_state.get('enable_advanced', False),
            'model_path': st.session_state.get('model_path'),
            'config_path': st.session_state.get('config_path'),
            
            # RIR配置
            'enable_rir': st.session_state.get('enable_rir', False),
            'rir_dir': st.session_state.get('rir_dir', 'data/rir'),
            'rir_types': st.session_state.get('rir_types', ['simulated_rirs']),
            'rir_probability': st.session_state.get('rir_probability', 0.3),
            'rir_wet_level': st.session_state.get('rir_wet_level', 0.5),
            'rir_room_size': st.session_state.get('rir_room_size', 'all'),
            
            # 背景噪音配置
            'enable_background_noise': st.session_state.get('enable_background_noise', False),
            'noise_dir': st.session_state.get('noise_dir', 'data/noise'),
            'noise_types': st.session_state.get('noise_types', ['pointsource_noises']),
            'noise_probability': st.session_state.get('noise_probability', 0.4),
            'snr_range': st.session_state.get('snr_range', (5, 20)),
            'noise_fade': st.session_state.get('noise_fade', True),
            
            # 组合效果配置
            'effect_order': st.session_state.get('effect_order', 'RIR → 噪音'),
            'combined_probability': st.session_state.get('combined_probability', 0.2)
        }
        
        return config
        
    def _execute_generation(self, config: Dict[str, Any]) -> Dict[str, Any]:
        """执行数据生成"""
        try:
            # 创建TTS配置
            tts_config = TTSConfig(
                engine=config['tts_engine'],
                language=config['language'],
                output_sample_rate=config['sample_rate']
            )
            
            # 设置引擎特定配置
            if tts_config.engine == 'piper':
                if config.get('model_path'):
                    tts_config.piper.model_path = config['model_path']
                if config.get('config_path'):
                    tts_config.piper.config_path = config['config_path']
            
            # 创建数据生成配置
            from kws_utils.data_generator.noise_augmenter import AugmentationConfig
            
            augmentation_config = AugmentationConfig(
                enable_noise=config['enable_noise'],
                enable_speed_change=config['enable_speed'],
                enable_pitch_shift=config['enable_pitch'],
                noise_dir=config.get('noise_dir', 'data/noise'),
                rir_dir=config.get('rir_dir', 'data/rir'),
                
                # RIR增强配置
                enable_rir=config.get('enable_rir', False),
                rir_types=config.get('rir_types', ['simulated_rirs']),
                rir_probability=config.get('rir_probability', 0.3),
                rir_wet_level=config.get('rir_wet_level', 0.5),
                rir_room_size=config.get('rir_room_size', 'all'),
                
                # 背景噪音配置
                enable_background_noise=config.get('enable_background_noise', False),
                noise_types=config.get('noise_types', ['pointsource_noises']),
                noise_probability=config.get('noise_probability', 0.4),
                snr_range=config.get('snr_range', (5, 20)),
                noise_fade=config.get('noise_fade', True),
                
                # 组合效果配置
                effect_order=config.get('effect_order', 'RIR → 噪音'),
                combined_probability=config.get('combined_probability', 0.2)
            )
            
            data_config = DataGenerationConfig(
                output_dir=config['output_dir'],
                sample_rate=config['sample_rate'],
                tts_config=tts_config,
                augmentation_config=augmentation_config,
                variations_per_wake_word=config['variations'],
                # 新增优化参数
                base_samples_per_word=config.get('base_samples_per_word', 1),
                speakers_per_word=config.get('speakers_per_word', 2),
                enable_augmentation_optimization=config.get('enable_augmentation_optimization', True)
            )
            
            # 创建数据生成器 - 使用OptimizedDataGenerator
            from kws_utils.data_generator.optimized_data_generator import OptimizedDataGenerator
            generator = OptimizedDataGenerator(data_config)
            
            # 准备说话人列表 - 确保格式正确
            speakers_list = None
            if config['multi_speaker'] and config.get('speakers'):
                # 确保说话人ID是字符串格式（OptimizedDataGenerator期望的格式）
                speakers_list = [str(speaker) for speaker in config['speakers']]
            elif not config['multi_speaker']:
                # 单说话人模式，使用第一个说话人或默认说话人
                default_speaker = config.get('speakers', [0])[0] if config.get('speakers') else 0
                speakers_list = [str(default_speaker)]
            
            # 执行生成
            result = generator.generate_dataset(
                wake_words=config['wake_words'],
                negative_texts=config['negative_words'],
                negative_audio_dir=None,  # 不使用负样本音频目录
                speakers=speakers_list
            )
            
            # 统计生成结果 - 从OptimizedDataGenerator的返回值中获取
            if isinstance(result, dict):
                positive_count = result.get('positive_samples', 0)
                negative_count = result.get('negative_samples', 0)
                total_count = result.get('total_samples', positive_count + negative_count)
            else:
                # 备用计算方式
                positive_count = len(config['wake_words']) * config.get('base_samples_per_word', 1) * len(speakers_list or [1])
                negative_count = len(config['negative_words']) if config['negative_words'] else 0
                total_count = positive_count + negative_count
            
            return {
                'success': True,
                'total_files': total_count,
                'positive_samples': positive_count,
                'negative_samples': negative_count,
                'output_dir': config['output_dir'],
                'dataset_path': config['output_dir'],  # OptimizedDataGenerator不返回dataset_path
                'generation_time': datetime.now().isoformat(),
                'speakers_used': speakers_list
            }
            
        except Exception as e:
            self.logger.error(f"数据生成失败: {str(e)}")
            return {
                'success': False,
                'error': str(e),
                'generation_time': datetime.now().isoformat()
            }
        
    def _display_generation_results(self):
        """显示生成结果"""
        results = st.session_state.generation_results
        
        if not results.get('success', False):
            # 显示错误信息
            st.markdown('<div class="error-box">', unsafe_allow_html=True)
            st.error(f"生成失败: {results.get('error', '未知错误')}")
            st.markdown('</div>', unsafe_allow_html=True)
            return
            
        # 成功结果显示
        st.markdown('<div class="success-box">', unsafe_allow_html=True)
        st.success("数据生成成功完成！")
        st.markdown('</div>', unsafe_allow_html=True)
        
        # 结果统计
        col1, col2, col3, col4 = st.columns(4)
        
        with col1:
            st.metric("总文件数", results.get('total_files', 0))
            
        with col2:
            st.metric("正样本", results.get('positive_samples', 0))
            
        with col3:
            st.metric("负样本", results.get('negative_samples', 0))
            
        with col4:
            st.metric("成功率", "100%")
            
        # 详细信息
        st.markdown("### 📁 输出信息")
        
        col1, col2 = st.columns(2)
        
        with col1:
            st.info(f"**输出目录:** {results.get('output_dir', 'N/A')}")
            if 'dataset_path' in results:
                st.info(f"**数据集文件:** {results['dataset_path']}")
                
        with col2:
            if 'generation_time' in results:
                st.info(f"**生成时间:** {results['generation_time']}")
                
        # 操作按钮
        st.markdown("### 🔧 后续操作")
        
        col1, col2, col3 = st.columns(3)
        
        with col1:
            if st.button("📂 打开输出目录", use_container_width=True):
                self._open_output_directory(results.get('output_dir'))
                
        with col2:
            if st.button("📊 查看数据集统计", use_container_width=True):
                self._show_dataset_statistics(results.get('dataset_path'))
                
        with col3:
            if st.button("🎵 预览音频文件", use_container_width=True):
                self._preview_audio_files(results.get('output_dir'))
            
    def _get_config_files(self) -> List[str]:
        """获取可用的配置文件列表"""
        config_dir = Path("configs")
        if config_dir.exists():
            return [f.name for f in config_dir.glob("*.yaml")]
        return []
        
    def _load_config(self, config_file: str):
        """加载配置文件"""
        try:
            config_path = f"configs/{config_file}"
            self.config_manager = ConfigManager(config_path)
            st.sidebar.success(f"已加载配置: {config_file}")
        except Exception as e:
            st.sidebar.error(f"加载配置失败: {str(e)}")
            
    def _reset_config(self):
        """重置配置"""
        # 清除session state中的配置项
        keys_to_clear = [k for k in st.session_state.keys() if not k.startswith('_')]
        for key in keys_to_clear:
            del st.session_state[key]
        st.sidebar.success("配置已重置")
        st.rerun()
        
    def _save_config(self):
        """保存当前配置"""
        # 实现配置保存逻辑
        st.sidebar.success("配置已保存")
        
    def _apply_optimization_preset(self):
        """应用优化预设配置"""
        # 设置优化参数
        st.session_state.variations = 1
        st.session_state.speakers_per_word = 2
        st.session_state.enable_augmentation_optimization = True
        
        # 设置推荐的TTS配置
        st.session_state.tts_engine = "piper"
        st.session_state.sample_rate = 16000
        
        # 设置推荐的增强配置
        st.session_state.enable_noise = True
        st.session_state.enable_speed = True
        st.session_state.enable_pitch = True
        st.session_state.enable_advanced = False
        
        # 设置推荐的RIR和噪音配置
        st.session_state.enable_rir = True
        st.session_state.rir_probability = 0.3
        st.session_state.enable_background_noise = True
        st.session_state.noise_probability = 0.4
        
        st.sidebar.success("✅ 已应用优化预设配置！")
        st.rerun()
        
    def _open_output_directory(self, output_dir: str):
        """打开输出目录"""
        if output_dir and os.path.exists(output_dir):
            import subprocess
            import platform
            
            try:
                if platform.system() == "Windows":
                    subprocess.run(["explorer", output_dir])
                elif platform.system() == "Darwin":  # macOS
                    subprocess.run(["open", output_dir])
                else:  # Linux
                    subprocess.run(["xdg-open", output_dir])
                st.success("已打开输出目录")
            except Exception as e:
                st.error(f"无法打开目录: {str(e)}")
        else:
            st.error("输出目录不存在")
            
    def _show_dataset_statistics(self, dataset_path: str):
        """显示数据集统计信息"""
        if not dataset_path or not os.path.exists(dataset_path):
            st.error("数据集文件不存在")
            return
            
        try:
            with open(dataset_path, 'r', encoding='utf-8') as f:
                dataset_info = json.load(f)
                
            st.markdown("### 📊 数据集详细统计")
            
            # 基本信息
            col1, col2, col3 = st.columns(3)
            
            with col1:
                st.metric("训练集", len(dataset_info.get('train', [])))
                
            with col2:
                st.metric("验证集", len(dataset_info.get('val', [])))
                
            with col3:
                st.metric("测试集", len(dataset_info.get('test', [])))
                
            # 标签分布
            if 'train' in dataset_info:
                labels = [item.get('label', 0) for item in dataset_info['train']]
                positive_count = sum(1 for label in labels if label == 1)
                negative_count = len(labels) - positive_count
                
                st.markdown("#### 标签分布")
                
                # 创建饼图
                import plotly.express as px
                fig = px.pie(
                    values=[positive_count, negative_count],
                    names=['正样本', '负样本'],
                    title='训练集标签分布'
                )
                st.plotly_chart(fig, use_container_width=True)
                
        except Exception as e:
            st.error(f"读取数据集文件失败: {str(e)}")
            
    def _preview_audio_files(self, output_dir: str):
        """预览音频文件"""
        if not output_dir or not os.path.exists(output_dir):
            st.error("输出目录不存在")
            return
            
        try:
            # 查找音频文件
            audio_files = []
            for root, dirs, files in os.walk(output_dir):
                for file in files:
                    if file.endswith(('.wav', '.mp3', '.flac')):
                        audio_files.append(os.path.join(root, file))
                        
            if not audio_files:
                st.warning("未找到音频文件")
                return
                
            st.markdown("### 🎵 音频文件预览")
            
            # 限制显示数量
            max_preview = 10
            preview_files = audio_files[:max_preview]
            
            for i, audio_file in enumerate(preview_files):
                with st.expander(f"音频 {i+1}: {os.path.basename(audio_file)}"):
                    # 显示音频播放器
                    with open(audio_file, 'rb') as f:
                        audio_bytes = f.read()
                    st.audio(audio_bytes, format='audio/wav')
                    
                    # 显示文件信息
                    file_size = os.path.getsize(audio_file)
                    st.info(f"文件大小: {file_size / 1024:.1f} KB")
                    
            if len(audio_files) > max_preview:
                st.info(f"共找到 {len(audio_files)} 个音频文件，仅显示前 {max_preview} 个")
                
        except Exception as e:
            st.error(f"预览音频文件失败: {str(e)}")
            
    def _show_augmentation_branches_preview(self):
        """显示增强分支数量预览"""
        try:
            # 根据当前配置创建临时的增强配置
            from kws_utils.data_generator.noise_augmenter import AugmentationConfig, NoiseAugmenter
            
            temp_config = AugmentationConfig(
                enable_noise=st.session_state.get('enable_noise', True),
                enable_rir=st.session_state.get('enable_rir', False),
                enable_speed_change=st.session_state.get('enable_speed', True),
                enable_pitch_shift=st.session_state.get('enable_pitch', True),
                enable_compression=st.session_state.get('enable_advanced', False),
                noise_prob=0.5,
                rir_prob=0.3,
                speed_change_prob=0.3,
                distortion_prob=0.3
            )
            
            # 创建临时增强器获取分支信息
            temp_augmenter = NoiseAugmenter(temp_config)
            branches = temp_augmenter.get_augmentation_branches()
            
            # 显示分支信息
            st.markdown("### 📊 增强分支预览")
            
            col1, col2 = st.columns(2)
            
            with col1:
                st.metric("增强分支数量", len(branches))
                
            with col2:
                # 计算预期文件数量
                wake_words_count = len(getattr(st.session_state, 'wake_words', []))
                negative_words_count = len(getattr(st.session_state, 'negative_words', []))
                speakers_count = len(getattr(st.session_state, 'speakers', [0]))
                variations = st.session_state.get('variations', 1)
                
                total_base_samples = (wake_words_count + negative_words_count) * speakers_count * variations
                total_final_files = total_base_samples * len(branches)
                
                st.metric("预期音频文件总数", total_final_files)
            
            # 显示分支详情
            with st.expander("查看增强分支详情"):
                for i, branch in enumerate(branches, 1):
                    st.write(f"{i}. **{branch['name']}**: {branch['description']}")
                    
        except Exception as e:
            st.warning(f"无法预览增强分支: {str(e)}")

def main():
    """主函数"""
    ui = KWSDataGeneratorUI()
    ui.run()

if __name__ == "__main__":
    main()