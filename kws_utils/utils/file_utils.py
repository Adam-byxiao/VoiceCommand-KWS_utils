"""
文件处理工具模块

提供文件和目录操作、路径处理等功能
"""

import os
import shutil
import json
import csv
from typing import List, Dict, Any, Optional, Union, Generator
from pathlib import Path
import hashlib
import zipfile
import tarfile
import logging
from datetime import datetime
import fnmatch

logger = logging.getLogger(__name__)


class FileUtils:
    """文件处理工具类"""
    
    @staticmethod
    def ensure_dir(dir_path: str) -> bool:
        """
        确保目录存在
        
        Args:
            dir_path: 目录路径
            
        Returns:
            bool: 是否成功
        """
        try:
            os.makedirs(dir_path, exist_ok=True)
            return True
        except Exception as e:
            logger.error(f"创建目录失败: {dir_path}, 错误: {str(e)}")
            return False
    
    @staticmethod
    def copy_file(src: str, dst: str, create_dirs: bool = True) -> bool:
        """
        复制文件
        
        Args:
            src: 源文件路径
            dst: 目标文件路径
            create_dirs: 是否创建目标目录
            
        Returns:
            bool: 是否成功
        """
        try:
            if not os.path.exists(src):
                logger.error(f"源文件不存在: {src}")
                return False
            
            if create_dirs:
                FileUtils.ensure_dir(os.path.dirname(dst))
            
            shutil.copy2(src, dst)
            logger.info(f"文件复制成功: {src} -> {dst}")
            return True
            
        except Exception as e:
            logger.error(f"文件复制失败: {src} -> {dst}, 错误: {str(e)}")
            return False
    
    @staticmethod
    def move_file(src: str, dst: str, create_dirs: bool = True) -> bool:
        """
        移动文件
        
        Args:
            src: 源文件路径
            dst: 目标文件路径
            create_dirs: 是否创建目标目录
            
        Returns:
            bool: 是否成功
        """
        try:
            if not os.path.exists(src):
                logger.error(f"源文件不存在: {src}")
                return False
            
            if create_dirs:
                FileUtils.ensure_dir(os.path.dirname(dst))
            
            shutil.move(src, dst)
            logger.info(f"文件移动成功: {src} -> {dst}")
            return True
            
        except Exception as e:
            logger.error(f"文件移动失败: {src} -> {dst}, 错误: {str(e)}")
            return False
    
    @staticmethod
    def delete_file(file_path: str) -> bool:
        """
        删除文件
        
        Args:
            file_path: 文件路径
            
        Returns:
            bool: 是否成功
        """
        try:
            if os.path.exists(file_path):
                os.remove(file_path)
                logger.info(f"文件删除成功: {file_path}")
            return True
            
        except Exception as e:
            logger.error(f"文件删除失败: {file_path}, 错误: {str(e)}")
            return False
    
    @staticmethod
    def delete_dir(dir_path: str, force: bool = False) -> bool:
        """
        删除目录
        
        Args:
            dir_path: 目录路径
            force: 是否强制删除非空目录
            
        Returns:
            bool: 是否成功
        """
        try:
            if not os.path.exists(dir_path):
                return True
            
            if force:
                shutil.rmtree(dir_path)
            else:
                os.rmdir(dir_path)  # 只能删除空目录
            
            logger.info(f"目录删除成功: {dir_path}")
            return True
            
        except Exception as e:
            logger.error(f"目录删除失败: {dir_path}, 错误: {str(e)}")
            return False
    
    @staticmethod
    def get_file_size(file_path: str) -> int:
        """
        获取文件大小
        
        Args:
            file_path: 文件路径
            
        Returns:
            文件大小(字节)，失败返回-1
        """
        try:
            if os.path.exists(file_path):
                return os.path.getsize(file_path)
            return -1
        except Exception as e:
            logger.error(f"获取文件大小失败: {file_path}, 错误: {str(e)}")
            return -1
    
    @staticmethod
    def get_file_hash(file_path: str, algorithm: str = 'md5') -> Optional[str]:
        """
        计算文件哈希值
        
        Args:
            file_path: 文件路径
            algorithm: 哈希算法 ('md5', 'sha1', 'sha256')
            
        Returns:
            哈希值字符串，失败返回None
        """
        try:
            if not os.path.exists(file_path):
                return None
            
            hash_obj = hashlib.new(algorithm)
            
            with open(file_path, 'rb') as f:
                for chunk in iter(lambda: f.read(4096), b""):
                    hash_obj.update(chunk)
            
            return hash_obj.hexdigest()
            
        except Exception as e:
            logger.error(f"计算文件哈希失败: {file_path}, 错误: {str(e)}")
            return None
    
    @staticmethod
    def find_files(directory: str, pattern: str = "*", recursive: bool = True) -> List[str]:
        """
        查找文件
        
        Args:
            directory: 搜索目录
            pattern: 文件名模式
            recursive: 是否递归搜索
            
        Returns:
            匹配的文件路径列表
        """
        try:
            if not os.path.exists(directory):
                logger.error(f"目录不存在: {directory}")
                return []
            
            files = []
            
            if recursive:
                for root, dirs, filenames in os.walk(directory):
                    for filename in filenames:
                        if fnmatch.fnmatch(filename, pattern):
                            files.append(os.path.join(root, filename))
            else:
                for filename in os.listdir(directory):
                    file_path = os.path.join(directory, filename)
                    if os.path.isfile(file_path) and fnmatch.fnmatch(filename, pattern):
                        files.append(file_path)
            
            logger.info(f"找到 {len(files)} 个匹配文件: {pattern}")
            return files
            
        except Exception as e:
            logger.error(f"查找文件失败: {directory}, 错误: {str(e)}")
            return []
    
    @staticmethod
    def read_text_file(file_path: str, encoding: str = 'utf-8') -> Optional[str]:
        """
        读取文本文件
        
        Args:
            file_path: 文件路径
            encoding: 编码格式
            
        Returns:
            文件内容，失败返回None
        """
        try:
            with open(file_path, 'r', encoding=encoding) as f:
                content = f.read()
            logger.debug(f"读取文本文件成功: {file_path}")
            return content
            
        except Exception as e:
            logger.error(f"读取文本文件失败: {file_path}, 错误: {str(e)}")
            return None
    
    @staticmethod
    def write_text_file(file_path: str, content: str, encoding: str = 'utf-8',
                       create_dirs: bool = True) -> bool:
        """
        写入文本文件
        
        Args:
            file_path: 文件路径
            content: 文件内容
            encoding: 编码格式
            create_dirs: 是否创建目录
            
        Returns:
            bool: 是否成功
        """
        try:
            if create_dirs:
                FileUtils.ensure_dir(os.path.dirname(file_path))
            
            with open(file_path, 'w', encoding=encoding) as f:
                f.write(content)
            
            logger.debug(f"写入文本文件成功: {file_path}")
            return True
            
        except Exception as e:
            logger.error(f"写入文本文件失败: {file_path}, 错误: {str(e)}")
            return False
    
    @staticmethod
    def read_json_file(file_path: str) -> Optional[Dict[str, Any]]:
        """
        读取JSON文件
        
        Args:
            file_path: 文件路径
            
        Returns:
            JSON数据，失败返回None
        """
        try:
            with open(file_path, 'r', encoding='utf-8') as f:
                data = json.load(f)
            logger.debug(f"读取JSON文件成功: {file_path}")
            return data
            
        except Exception as e:
            logger.error(f"读取JSON文件失败: {file_path}, 错误: {str(e)}")
            return None
    
    @staticmethod
    def write_json_file(file_path: str, data: Dict[str, Any], 
                       indent: int = 2, create_dirs: bool = True) -> bool:
        """
        写入JSON文件
        
        Args:
            file_path: 文件路径
            data: JSON数据
            indent: 缩进空格数
            create_dirs: 是否创建目录
            
        Returns:
            bool: 是否成功
        """
        try:
            if create_dirs:
                FileUtils.ensure_dir(os.path.dirname(file_path))
            
            with open(file_path, 'w', encoding='utf-8') as f:
                json.dump(data, f, indent=indent, ensure_ascii=False)
            
            logger.debug(f"写入JSON文件成功: {file_path}")
            return True
            
        except Exception as e:
            logger.error(f"写入JSON文件失败: {file_path}, 错误: {str(e)}")
            return False
    
    @staticmethod
    def read_csv_file(file_path: str, delimiter: str = ',') -> Optional[List[Dict[str, str]]]:
        """
        读取CSV文件
        
        Args:
            file_path: 文件路径
            delimiter: 分隔符
            
        Returns:
            CSV数据列表，失败返回None
        """
        try:
            data = []
            with open(file_path, 'r', encoding='utf-8', newline='') as f:
                reader = csv.DictReader(f, delimiter=delimiter)
                for row in reader:
                    data.append(row)
            
            logger.debug(f"读取CSV文件成功: {file_path}, {len(data)} 行")
            return data
            
        except Exception as e:
            logger.error(f"读取CSV文件失败: {file_path}, 错误: {str(e)}")
            return None
    
    @staticmethod
    def write_csv_file(file_path: str, data: List[Dict[str, Any]], 
                      delimiter: str = ',', create_dirs: bool = True) -> bool:
        """
        写入CSV文件
        
        Args:
            file_path: 文件路径
            data: CSV数据列表
            delimiter: 分隔符
            create_dirs: 是否创建目录
            
        Returns:
            bool: 是否成功
        """
        try:
            if not data:
                logger.warning("CSV数据为空")
                return False
            
            if create_dirs:
                FileUtils.ensure_dir(os.path.dirname(file_path))
            
            fieldnames = data[0].keys()
            
            with open(file_path, 'w', encoding='utf-8', newline='') as f:
                writer = csv.DictWriter(f, fieldnames=fieldnames, delimiter=delimiter)
                writer.writeheader()
                writer.writerows(data)
            
            logger.debug(f"写入CSV文件成功: {file_path}, {len(data)} 行")
            return True
            
        except Exception as e:
            logger.error(f"写入CSV文件失败: {file_path}, 错误: {str(e)}")
            return False
    
    @staticmethod
    def create_archive(source_dir: str, archive_path: str, 
                      format: str = 'zip') -> bool:
        """
        创建压缩包
        
        Args:
            source_dir: 源目录
            archive_path: 压缩包路径
            format: 压缩格式 ('zip', 'tar', 'tar.gz')
            
        Returns:
            bool: 是否成功
        """
        try:
            if not os.path.exists(source_dir):
                logger.error(f"源目录不存在: {source_dir}")
                return False
            
            FileUtils.ensure_dir(os.path.dirname(archive_path))
            
            if format == 'zip':
                with zipfile.ZipFile(archive_path, 'w', zipfile.ZIP_DEFLATED) as zipf:
                    for root, dirs, files in os.walk(source_dir):
                        for file in files:
                            file_path = os.path.join(root, file)
                            arcname = os.path.relpath(file_path, source_dir)
                            zipf.write(file_path, arcname)
            
            elif format in ['tar', 'tar.gz']:
                mode = 'w:gz' if format == 'tar.gz' else 'w'
                with tarfile.open(archive_path, mode) as tarf:
                    tarf.add(source_dir, arcname=os.path.basename(source_dir))
            
            else:
                logger.error(f"不支持的压缩格式: {format}")
                return False
            
            logger.info(f"创建压缩包成功: {archive_path}")
            return True
            
        except Exception as e:
            logger.error(f"创建压缩包失败: {archive_path}, 错误: {str(e)}")
            return False
    
    @staticmethod
    def extract_archive(archive_path: str, extract_dir: str) -> bool:
        """
        解压压缩包
        
        Args:
            archive_path: 压缩包路径
            extract_dir: 解压目录
            
        Returns:
            bool: 是否成功
        """
        try:
            if not os.path.exists(archive_path):
                logger.error(f"压缩包不存在: {archive_path}")
                return False
            
            FileUtils.ensure_dir(extract_dir)
            
            if archive_path.endswith('.zip'):
                with zipfile.ZipFile(archive_path, 'r') as zipf:
                    zipf.extractall(extract_dir)
            
            elif archive_path.endswith(('.tar', '.tar.gz', '.tgz')):
                with tarfile.open(archive_path, 'r:*') as tarf:
                    tarf.extractall(extract_dir)
            
            else:
                logger.error(f"不支持的压缩格式: {archive_path}")
                return False
            
            logger.info(f"解压成功: {archive_path} -> {extract_dir}")
            return True
            
        except Exception as e:
            logger.error(f"解压失败: {archive_path}, 错误: {str(e)}")
            return False
    
    @staticmethod
    def get_dir_size(dir_path: str) -> int:
        """
        获取目录大小
        
        Args:
            dir_path: 目录路径
            
        Returns:
            目录大小(字节)
        """
        try:
            total_size = 0
            for dirpath, dirnames, filenames in os.walk(dir_path):
                for filename in filenames:
                    file_path = os.path.join(dirpath, filename)
                    if os.path.exists(file_path):
                        total_size += os.path.getsize(file_path)
            return total_size
            
        except Exception as e:
            logger.error(f"获取目录大小失败: {dir_path}, 错误: {str(e)}")
            return 0
    
    @staticmethod
    def clean_directory(dir_path: str, keep_patterns: Optional[List[str]] = None,
                       older_than_days: Optional[int] = None) -> int:
        """
        清理目录
        
        Args:
            dir_path: 目录路径
            keep_patterns: 保留的文件模式列表
            older_than_days: 删除多少天前的文件
            
        Returns:
            删除的文件数量
        """
        try:
            if not os.path.exists(dir_path):
                return 0
            
            deleted_count = 0
            current_time = datetime.now().timestamp()
            
            for root, dirs, files in os.walk(dir_path, topdown=False):
                for filename in files:
                    file_path = os.path.join(root, filename)
                    
                    # 检查是否需要保留
                    should_keep = False
                    if keep_patterns:
                        for pattern in keep_patterns:
                            if fnmatch.fnmatch(filename, pattern):
                                should_keep = True
                                break
                    
                    if should_keep:
                        continue
                    
                    # 检查文件年龄
                    if older_than_days:
                        file_time = os.path.getmtime(file_path)
                        age_days = (current_time - file_time) / (24 * 3600)
                        if age_days < older_than_days:
                            continue
                    
                    # 删除文件
                    if FileUtils.delete_file(file_path):
                        deleted_count += 1
                
                # 尝试删除空目录
                try:
                    if not os.listdir(root):
                        os.rmdir(root)
                except:
                    pass
            
            logger.info(f"清理目录完成: {dir_path}, 删除 {deleted_count} 个文件")
            return deleted_count
            
        except Exception as e:
            logger.error(f"清理目录失败: {dir_path}, 错误: {str(e)}")
            return 0
    
    @staticmethod
    def format_file_size(size_bytes: int) -> str:
        """
        格式化文件大小
        
        Args:
            size_bytes: 文件大小(字节)
            
        Returns:
            格式化的大小字符串
        """
        if size_bytes == 0:
            return "0B"
        
        size_names = ["B", "KB", "MB", "GB", "TB"]
        i = 0
        while size_bytes >= 1024 and i < len(size_names) - 1:
            size_bytes /= 1024.0
            i += 1
        
        return f"{size_bytes:.1f}{size_names[i]}"


def main():
    """测试函数"""
    # 创建测试目录
    test_dir = "test_files"
    FileUtils.ensure_dir(test_dir)
    
    # 测试文本文件操作
    test_file = os.path.join(test_dir, "test.txt")
    content = "这是测试内容\n第二行内容"
    
    if FileUtils.write_text_file(test_file, content):
        read_content = FileUtils.read_text_file(test_file)
        print(f"文本文件内容: {read_content}")
    
    # 测试JSON文件操作
    json_file = os.path.join(test_dir, "test.json")
    json_data = {"name": "测试", "value": 123, "list": [1, 2, 3]}
    
    if FileUtils.write_json_file(json_file, json_data):
        read_data = FileUtils.read_json_file(json_file)
        print(f"JSON数据: {read_data}")
    
    # 测试文件查找
    files = FileUtils.find_files(test_dir, "*.txt")
    print(f"找到的文件: {files}")
    
    # 测试文件信息
    file_size = FileUtils.get_file_size(test_file)
    print(f"文件大小: {FileUtils.format_file_size(file_size)}")
    
    file_hash = FileUtils.get_file_hash(test_file)
    print(f"文件哈希: {file_hash}")
    
    # 清理测试文件
    FileUtils.delete_dir(test_dir, force=True)
    
    print("文件工具模块测试完成")


if __name__ == "__main__":
    main()