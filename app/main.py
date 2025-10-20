#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
VoiceCommand-KWS工具集 - 主入口
===============================

整合KWS数据生成工具和TTS播报工具的主界面。
提供统一的入口点和导航功能。
"""

import streamlit as st
import sys
from pathlib import Path

# 添加项目根目录到Python路径
project_root = Path(__file__).parent.parent
sys.path.insert(0, str(project_root))

from app.kws_data_generator_ui import KWSDataGeneratorUI
from app.tts_broadcast_ui import TTSBroadcastUI
from app.long_text_tts_player import LongTextTTSPlayer

# 页面配置
st.set_page_config(
    page_title="VoiceCommand-KWS工具集",
    page_icon="🎙️",
    layout="wide",
    initial_sidebar_state="expanded"
)

# 自定义CSS样式
st.markdown("""
<style>
.main-title {
    font-size: 3rem;
    font-weight: bold;
    color: #1f4e79;
    text-align: center;
    margin-bottom: 2rem;
    text-shadow: 2px 2px 4px rgba(0,0,0,0.1);
}
.tool-card {
    background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
    border-radius: 15px;
    padding: 2rem;
    margin: 1rem 0;
    color: white;
    box-shadow: 0 8px 32px rgba(0,0,0,0.1);
    transition: transform 0.3s ease;
}
.tool-card:hover {
    transform: translateY(-5px);
}
.tool-title {
    font-size: 1.8rem;
    font-weight: bold;
    margin-bottom: 1rem;
}
.tool-description {
    font-size: 1.1rem;
    line-height: 1.6;
    margin-bottom: 1.5rem;
}
.feature-list {
    list-style: none;
    padding: 0;
}
.feature-list li {
    padding: 0.3rem 0;
    position: relative;
    padding-left: 1.5rem;
}
.feature-list li:before {
    content: "✓";
    position: absolute;
    left: 0;
    color: #4CAF50;
    font-weight: bold;
}
.nav-button {
    background: rgba(255,255,255,0.2);
    border: 2px solid rgba(255,255,255,0.3);
    border-radius: 10px;
    color: white;
    padding: 0.8rem 2rem;
    font-size: 1.1rem;
    font-weight: bold;
    cursor: pointer;
    transition: all 0.3s ease;
    text-decoration: none;
    display: inline-block;
    text-align: center;
}
.nav-button:hover {
    background: rgba(255,255,255,0.3);
    border-color: rgba(255,255,255,0.5);
    transform: scale(1.05);
}
.sidebar-info {
    background-color: #f0f8ff;
    border: 1px solid #b0d4f1;
    border-radius: 10px;
    padding: 1rem;
    margin: 1rem 0;
}
</style>
""", unsafe_allow_html=True)

def main():
    """主函数"""
    
    # 侧边栏导航
    st.sidebar.markdown("## 🎙️ VoiceCommand-KWS工具集")
    st.sidebar.markdown("---")
    
    # 初始化session state
    if 'selected_tool' not in st.session_state:
        st.session_state.selected_tool = "主页"
    
    # 工具选择
    selected_tool = st.sidebar.selectbox(
        "选择工具",
        ["主页", "KWS数据生成工具", "TTS播报工具", "长句TTS播放器"],
        index=["主页", "KWS数据生成工具", "TTS播报工具", "长句TTS播放器"].index(st.session_state.selected_tool),
        key="tool_selector"
    )
    
    # 同步session state
    if selected_tool != st.session_state.selected_tool:
        st.session_state.selected_tool = selected_tool
        st.rerun()
    
    # 侧边栏信息
    st.sidebar.markdown('<div class="sidebar-info">', unsafe_allow_html=True)
    st.sidebar.markdown("""
    ### 📋 工具说明
    
    **KWS数据生成工具**
    - 生成唤醒词训练数据
    - 支持多种TTS引擎
    - 音频增强和数据集创建
    
    **TTS播报工具**
    - 文本转语音播报
    - 批量处理功能
    - 多种音频效果
    
    **长句TTS播放器**
    - JSON文本逐句播放
    - 交互式句子选择
    - 自动暂停控制
    """)
    st.sidebar.markdown('</div>', unsafe_allow_html=True)
    
    st.sidebar.markdown("---")
    st.sidebar.markdown("""
    ### 🔧 系统信息
    - Python 3.8+
    - Streamlit Web界面
    - 支持多种音频格式
    """)
    
    # 主内容区域
    if selected_tool == "主页":
        render_home_page()
    elif selected_tool == "KWS数据生成工具":
        kws_ui = KWSDataGeneratorUI()
        kws_ui.run()
    elif selected_tool == "TTS播报工具":
        tts_ui = TTSBroadcastUI()
        tts_ui.run()
    elif selected_tool == "长句TTS播放器":
        player = LongTextTTSPlayer()
        player.render_ui()

def render_home_page():
    """渲染主页"""
    
    # 主标题
    st.markdown('<h1 class="main-title">🎙️ VoiceCommand-KWS工具集</h1>', unsafe_allow_html=True)
    
    # 工具介绍
    col1, col2, col3 = st.columns(3)
    
    with col1:
        st.markdown("""
        <div class="tool-card">
            <div class="tool-title">🎯 KWS数据生成工具</div>
            <div class="tool-description">
                专业的关键词唤醒(KWS)训练数据生成工具，支持多种TTS引擎和音频增强技术。
            </div>
            <ul class="feature-list">
                <li>多种TTS引擎支持(Piper, Coqui, 系统TTS)</li>
                <li>智能正负样本生成</li>
                <li>音频增强和噪声添加</li>
                <li>自动数据集划分</li>
                <li>批量处理和进度监控</li>
            </ul>
        </div>
        """, unsafe_allow_html=True)
        
        if st.button("🚀 启动KWS工具", key="kws_button", use_container_width=True):
            st.session_state.selected_tool = "KWS数据生成工具"
            st.rerun()
    
    with col2:
        st.markdown("""
        <div class="tool-card">
            <div class="tool-title">📢 TTS播报工具</div>
            <div class="tool-description">
                高效的文本转语音播报工具，支持单句和批量播报，提供丰富的音频效果。
            </div>
            <ul class="feature-list">
                <li>多种语音引擎和说话人</li>
                <li>实时参数调节</li>
                <li>批量播报队列管理</li>
                <li>播报历史和统计</li>
                <li>音频文件自动保存</li>
            </ul>
        </div>
        """, unsafe_allow_html=True)
        
        if st.button("🚀 启动TTS工具", key="tts_button", use_container_width=True):
            st.session_state.selected_tool = "TTS播报工具"
            st.rerun()
    
    with col3:
        st.markdown("""
        <div class="tool-card">
            <div class="tool-title">📖 长句TTS播放器</div>
            <div class="tool-description">
                专业的长句文本TTS播放工具，支持JSON文件导入，逐句播放和交互式控制。
            </div>
            <ul class="feature-list">
                <li>JSON文件格式支持</li>
                <li>逐句文本显示</li>
                <li>交互式句子选择</li>
                <li>自动暂停播放</li>
                <li>播放进度跟踪</li>
            </ul>
        </div>
        """, unsafe_allow_html=True)
        
        if st.button("🚀 启动长句播放器", key="long_text_button", use_container_width=True):
            st.session_state.selected_tool = "长句TTS播放器"
            st.rerun()
    
    # 快速开始指南
    st.markdown("---")
    st.markdown("## 🚀 快速开始")
    
    tab1, tab2, tab3 = st.tabs(["📖 使用指南", "⚙️ 环境配置", "❓ 常见问题"])
    
    with tab1:
        st.markdown("""
        ### KWS数据生成工具使用流程
        
        1. **配置TTS引擎**: 选择合适的TTS引擎和说话人
        2. **输入唤醒词**: 设置正样本唤醒词和负样本文本
        3. **音频增强**: 配置噪声、混响等音频效果
        4. **生成数据**: 开始生成训练数据集
        5. **查看结果**: 预览生成的音频和数据集统计
        
        ### TTS播报工具使用流程
        
        1. **文本输入**: 手动输入、文件上传或选择模板
        2. **参数调节**: 设置语速、音调、音量等参数
        3. **单句播报**: 快速测试和调节效果
        4. **批量播报**: 添加到队列进行批量处理
        5. **历史管理**: 查看播报历史和统计信息
        """)
    
    with tab2:
        st.markdown("""
        ### 环境要求
        
        ```bash
        # Python版本
        Python 3.8+
        
        # 核心依赖
        streamlit
        numpy
        soundfile
        librosa
        
        # TTS引擎
        piper-tts  # Piper引擎
        TTS        # Coqui引擎
        pyttsx3    # 系统TTS
        
        # 音频处理
        sox
        ffmpeg
        ```
        
        ### 安装步骤
        
        1. 克隆项目仓库
        2. 安装Python依赖: `pip install -r requirements.txt`
        3. 配置TTS模型路径
        4. 运行工具: `streamlit run app/main.py`
        """)
    
    with tab3:
        st.markdown("""
        ### 常见问题解答
        
        **Q: TTS引擎无法加载怎么办？**
        A: 检查模型文件路径是否正确，确保相关依赖已安装。
        
        **Q: 生成的音频质量不佳？**
        A: 尝试调整采样率、音频增强参数，或更换TTS引擎。
        
        **Q: 批量处理速度慢？**
        A: 可以调整批量大小，或在配置中禁用不必要的音频效果。
        
        **Q: 如何自定义说话人？**
        A: 在Piper引擎中可以指定说话人ID，或使用多说话人模式。
        
        **Q: 支持哪些音频格式？**
        A: 支持WAV、MP3、FLAC等常见格式的输入和输出。
        """)
    
    # 项目信息
    st.markdown("---")
    st.markdown("""
    <div style="text-align: center; color: #666; margin-top: 2rem;">
        <p>🎙️ VoiceCommand-KWS工具集 | 专业的语音数据处理解决方案</p>
        <p>Built with ❤️ using Streamlit and Python</p>
    </div>
    """, unsafe_allow_html=True)

if __name__ == "__main__":
    main()