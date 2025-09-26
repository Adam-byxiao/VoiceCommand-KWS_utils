#!/usr/bin/env python3
"""
生成VITS-VCTK模型的完整配置文件
"""

import json
import os

def read_tokens_file(tokens_path):
    """读取tokens.txt文件并生成phoneme_id_map"""
    phoneme_id_map = {}
    
    with open(tokens_path, 'r', encoding='utf-8') as f:
        for line in f:
            line = line.strip()
            if line:
                parts = line.split(' ')
                if len(parts) == 2:
                    symbol = parts[0]
                    symbol_id = int(parts[1])
                    phoneme_id_map[symbol] = symbol_id
    
    return phoneme_id_map

def generate_speaker_id_map(num_speakers):
    """生成说话人ID映射"""
    speaker_id_map = {}
    for i in range(num_speakers):
        speaker_id_map[str(i)] = i
    return speaker_id_map

def main():
    tokens_path = "model/vits-vctk/tokens.txt"
    output_path = "model/vits-vctk/vits-vctk.onnx.json"
    
    # 读取符号映射
    phoneme_id_map = read_tokens_file(tokens_path)
    
    # 添加BOS和EOS标记（如果不存在）
    if '^' not in phoneme_id_map:
        phoneme_id_map['^'] = [len(phoneme_id_map)]
    if '$' not in phoneme_id_map:
        phoneme_id_map['$'] = [len(phoneme_id_map)]
    
    num_symbols = len(phoneme_id_map)
    
    # 生成说话人映射（VCTK有108个说话人）
    num_speakers = 108
    speaker_id_map = generate_speaker_id_map(num_speakers)
    
    # 创建完整配置
    config = {
        "audio": {
            "sample_rate": 22050
        },
        "espeak": {
            "voice": "en-us"
        },
        "inference": {
            "noise_scale": 0.667,
            "length_scale": 1.0,
            "noise_w": 0.8
        },
        "phoneme_type": "espeak",
        "phoneme_map": {},
        "phoneme_id_map": phoneme_id_map,
        "speaker_id_map": speaker_id_map,
        "num_speakers": num_speakers,
        "num_symbols": num_symbols,
        "dataset": "vctk",
        "language": {
            "code": "en",
            "family": "en",
            "region": "US", 
            "name_native": "English",
            "name_english": "English",
            "country_english": "United States"
        },
        "version": "1.0.0",
        "description": f"VITS model trained on VCTK dataset with {num_speakers} speakers and {num_symbols} symbols"
    }
    
    # 保存配置文件
    with open(output_path, 'w', encoding='utf-8') as f:
        json.dump(config, f, indent=2, ensure_ascii=False)
    
    print(f"✓ 配置文件已生成: {output_path}")
    print(f"  - 符号数量: {num_symbols}")
    print(f"  - 说话人数量: {num_speakers}")
    print(f"  - 音素映射条目: {len(phoneme_id_map)}")

if __name__ == "__main__":
    main()