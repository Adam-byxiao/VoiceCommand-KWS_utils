#!/usr/bin/env python3
import os
from pathlib import Path

# 测试路径解析
rir_list_file = r'd:\work\Repository\VoiceCommand-KWS_utils\data\rir\rir_list'
base_dir = r'd:\work\Repository\VoiceCommand-KWS_utils\data\rir'

print("测试路径解析...")
with open(rir_list_file, 'r') as f:
    lines = f.readlines()[:5]
    for line in lines:
        line = line.strip()
        if 'RIRS_NOISES/' in line:
            start_idx = line.find('RIRS_NOISES/')
            audio_path = line[start_idx:].split()[0]
            full_path = os.path.join(base_dir, audio_path)
            print(f'原始行: {line}')
            print(f'提取路径: {audio_path}')
            print(f'完整路径: {full_path}')
            print(f'文件存在: {os.path.exists(full_path)}')
            print('---')

# 检查目录结构
print("\n检查目录结构:")
rirs_dir = os.path.join(base_dir, "RIRS_NOISES", "real_rirs_isotropic_noises")
print(f"RIRS目录: {rirs_dir}")
print(f"目录存在: {os.path.exists(rirs_dir)}")
if os.path.exists(rirs_dir):
    files = os.listdir(rirs_dir)
    print(f"文件数量: {len(files)}")
    if files:
        print(f"前5个文件: {files[:5]}")