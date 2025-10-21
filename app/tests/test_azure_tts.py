"""
Azure TTS测试脚本
借鉴官方示例的简洁实现方式
"""

import os
import json
import azure.cognitiveservices.speech as speechsdk


def load_config():
    """加载Azure配置"""
    config_path = "configs/azure_config.json"
    
    # 如果配置文件不存在，创建示例配置
    if not os.path.exists(config_path):
        sample_config = {
            "SubscriptionKey": "YOUR_SUBSCRIPTION_KEY",
            "Region": "eastus",
            "Note": "请将SubscriptionKey替换为您的Azure Speech服务订阅密钥"
        }
        
        with open(config_path, 'w', encoding='utf-8') as f:
            json.dump(sample_config, f, indent=2, ensure_ascii=False)
        
        print(f"已创建示例配置文件: {config_path}")
        print("请编辑配置文件，填入您的Azure Speech服务密钥")
        return None, None
    
    # 加载配置
    with open(config_path, 'r', encoding='utf-8') as f:
        config = json.load(f)
    
    subscription_key = config.get("SubscriptionKey", "")
    region = config.get("Region", "eastus")
    
    if subscription_key == "YOUR_SUBSCRIPTION_KEY" or not subscription_key:
        print("请在configs/azure_config.json中设置正确的订阅密钥")
        return None, None
    
    return subscription_key, region


def test_basic_synthesis():
    """测试基本语音合成功能"""
    print("=== 基本语音合成测试 ===")
    
    # 加载配置
    subscription_key, region = load_config()
    if not subscription_key:
        return False
    
    try:
        # 创建语音配置
        speech_config = speechsdk.SpeechConfig(subscription=subscription_key, region=region)
        speech_config.speech_synthesis_voice_name = "zh-CN-XiaoxiaoNeural"
        
        # 创建语音合成器（输出到扬声器）
        speech_synthesizer = speechsdk.SpeechSynthesizer(speech_config=speech_config)
        
        # 测试文本
        text = "你好，这是Azure TTS语音合成测试。"
        print(f"合成文本: {text}")
        
        # 执行语音合成
        result = speech_synthesizer.speak_text_async(text).get()
        
        # 检查结果
        if result.reason == speechsdk.ResultReason.SynthesizingAudioCompleted:
            print("✅ 语音合成成功")
            return True
        elif result.reason == speechsdk.ResultReason.Canceled:
            cancellation_details = result.cancellation_details
            print(f"❌ 语音合成被取消: {cancellation_details.reason}")
            if cancellation_details.reason == speechsdk.CancellationReason.Error:
                print(f"错误详情: {cancellation_details.error_details}")
            return False
        
    except Exception as e:
        print(f"❌ 语音合成失败: {str(e)}")
        return False


def test_file_synthesis():
    """测试语音合成到文件"""
    print("\n=== 文件合成测试 ===")
    
    # 加载配置
    subscription_key, region = load_config()
    if not subscription_key:
        return False
    
    try:
        # 创建输出目录
        output_dir = "output"
        if not os.path.exists(output_dir):
            os.makedirs(output_dir)
        
        # 创建语音配置
        speech_config = speechsdk.SpeechConfig(subscription=subscription_key, region=region)
        
        # 测试不同语音
        test_voices = [
            ("zh-CN-XiaoxiaoNeural", "你好，我是晓晓，很高兴为您服务。"),
            ("zh-CN-YunxiNeural", "大家好，我是云希，这是语音合成测试。"),
            ("en-US-AriaNeural", "Hello, this is Aria. Welcome to Azure TTS test.")
        ]
        
        for voice_name, text in test_voices:
            print(f"\n--- 测试语音: {voice_name} ---")
            print(f"合成文本: {text}")
            
            # 设置语音
            speech_config.speech_synthesis_voice_name = voice_name
            
            # 设置输出文件
            output_file = os.path.join(output_dir, f"azure_tts_{voice_name.replace('-', '_')}.wav")
            audio_config = speechsdk.audio.AudioOutputConfig(filename=output_file)
            
            # 创建语音合成器
            speech_synthesizer = speechsdk.SpeechSynthesizer(
                speech_config=speech_config, 
                audio_config=audio_config
            )
            
            # 执行语音合成
            result = speech_synthesizer.speak_text_async(text).get()
            
            # 检查结果
            if result.reason == speechsdk.ResultReason.SynthesizingAudioCompleted:
                file_size = os.path.getsize(output_file) if os.path.exists(output_file) else 0
                print(f"✅ 文件生成成功: {output_file} ({file_size} 字节)")
            elif result.reason == speechsdk.ResultReason.Canceled:
                cancellation_details = result.cancellation_details
                print(f"❌ 合成失败: {cancellation_details.reason}")
                if cancellation_details.reason == speechsdk.CancellationReason.Error:
                    print(f"错误详情: {cancellation_details.error_details}")
        
        return True
        
    except Exception as e:
        print(f"❌ 文件合成失败: {str(e)}")
        return False


def test_ssml_synthesis():
    """测试SSML语音合成"""
    print("\n=== SSML合成测试 ===")
    
    # 加载配置
    subscription_key, region = load_config()
    if not subscription_key:
        return False
    
    try:
        # 创建语音配置
        speech_config = speechsdk.SpeechConfig(subscription=subscription_key, region=region)
        
        # 创建语音合成器
        speech_synthesizer = speechsdk.SpeechSynthesizer(speech_config=speech_config)
        
        # SSML文本
        ssml_text = """
        <speak version="1.0" xmlns="http://www.w3.org/2001/10/synthesis" xml:lang="zh-CN">
            <voice name="zh-CN-XiaoxiaoNeural">
                <prosody rate="medium" pitch="medium">
                    这是一个SSML语音合成测试。
                </prosody>
                <break time="500ms"/>
                <prosody rate="slow" pitch="low">
                    我可以调整语速和音调。
                </prosody>
                <break time="500ms"/>
                <prosody rate="fast" pitch="high">
                    也可以说得快一些，音调高一些！
                </prosody>
            </voice>
        </speak>
        """
        
        print("使用SSML进行语音合成...")
        
        # 执行SSML合成
        result = speech_synthesizer.speak_ssml_async(ssml_text).get()
        
        # 检查结果
        if result.reason == speechsdk.ResultReason.SynthesizingAudioCompleted:
            print("✅ SSML语音合成成功")
            return True
        elif result.reason == speechsdk.ResultReason.Canceled:
            cancellation_details = result.cancellation_details
            print(f"❌ SSML合成失败: {cancellation_details.reason}")
            if cancellation_details.reason == speechsdk.CancellationReason.Error:
                print(f"错误详情: {cancellation_details.error_details}")
            return False
        
    except Exception as e:
        print(f"❌ SSML合成失败: {str(e)}")
        return False


def main():
    """主函数"""
    print("Azure TTS 简化测试脚本")
    print("基于官方示例的简洁实现")
    print("=" * 50)
    
    try:
        # 基本语音合成测试
        if not test_basic_synthesis():
            print("\n❌ 基本测试失败，请检查配置")
            return
        
        # 文件合成测试
        if not test_file_synthesis():
            print("\n❌ 文件合成测试失败")
            return
        
        # SSML合成测试（可选）
        print("\n" + "=" * 50)
        choice = input("是否进行SSML合成测试？(y/n): ").lower().strip()
        if choice in ['y', 'yes', '是']:
            test_ssml_synthesis()
        
        print("\n" + "=" * 50)
        print("✅ 所有测试完成！")
        print("生成的音频文件位于 'output' 目录中")
        
    except KeyboardInterrupt:
        print("\n测试被用户中断")
    except Exception as e:
        print(f"\n❌ 测试过程中出现错误: {str(e)}")


if __name__ == "__main__":
    main()