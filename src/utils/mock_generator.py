import os
import sys
import pandas as pd
from typing import List, Dict, Optional
from datetime import datetime

# 确保可以导入同级和上级模块
src_dir = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if src_dir not in sys.path:
    sys.path.insert(0, src_dir)

from platforms.base import BasePlatform, PlatformType
from platforms.wechat import WeChatPlatform
from platforms.zhihu import ZhihuPlatform
from platforms.weibo import WeiboPlatform
from platforms.toutiao import ToutiaoPlatform
from platforms.xiaohongshu import XiaohongshuPlatform
from platforms.douyin import DouyinPlatform


class MockGenerator:
    """
    模拟数据生成器
    用于生成各平台的模拟数据，以便测试抽取逻辑
    """
    
    # 平台处理器映射
    platform_handlers: Dict[str, type] = {
        "微信公众号": WeChatPlatform,
        "知乎": ZhihuPlatform,
        "微博": WeiboPlatform,
        "今日头条": ToutiaoPlatform,
        "小红书": XiaohongshuPlatform,
        "抖音": DouyinPlatform
    }
    
    @classmethod
    def get_supported_platforms(cls) -> List[str]:
        """
        获取所有支持的平台名称
        
        Returns:
            List[str]: 平台名称列表
        """
        return list(cls.platform_handlers.keys())
    
    @classmethod
    def generate_platform_data(cls, 
                                platform_name: str, 
                                count: int = 10) -> pd.DataFrame:
        """
        生成指定平台的模拟数据
        
        Args:
            platform_name: 平台名称
            count: 生成的数据条数
            
        Returns:
            pd.DataFrame: 模拟数据框
        """
        # 查找平台处理器
        handler_class = cls.platform_handlers.get(platform_name)
        
        if handler_class is None:
            # 尝试模糊匹配
            normalized_name = platform_name.lower().replace(' ', '')
            for name, handler in cls.platform_handlers.items():
                normalized = name.lower().replace(' ', '')
                if normalized_name in normalized or normalized in normalized_name:
                    handler_class = handler
                    break
            
            if handler_class is None:
                raise ValueError(f"不支持的平台: {platform_name}，支持的平台: {cls.get_supported_platforms()}")
        
        # 生成模拟数据
        handler = handler_class()
        return handler.generate_mock_data(count)
    
    @classmethod
    def generate_all_platforms_data(cls, 
                                      count_per_platform: int = 10,
                                      platforms: Optional[List[str]] = None) -> Dict[str, pd.DataFrame]:
        """
        生成所有平台的模拟数据
        
        Args:
            count_per_platform: 每个平台生成的数据条数
            platforms: 指定要生成的平台列表，如果为None则生成所有平台
            
        Returns:
            Dict[str, pd.DataFrame]: 平台名称到数据框的映射
        """
        if platforms is None:
            platforms = cls.get_supported_platforms()
        
        result = {}
        for platform in platforms:
            try:
                result[platform] = cls.generate_platform_data(platform, count_per_platform)
            except Exception as e:
                print(f"生成 {platform} 模拟数据失败: {e}")
        
        return result
    
    @classmethod
    def export_mock_data(cls, 
                          platform_name: str, 
                          output_path: str,
                          count: int = 10,
                          file_format: str = "xlsx") -> str:
        """
        导出模拟数据到文件
        
        Args:
            platform_name: 平台名称
            output_path: 输出文件路径
            count: 生成的数据条数
            file_format: 文件格式，支持 'xlsx', 'xls', 'csv'
            
        Returns:
            str: 输出文件路径
        """
        # 生成模拟数据
        df = cls.generate_platform_data(platform_name, count)
        
        # 确保输出目录存在
        output_dir = os.path.dirname(output_path)
        if output_dir and not os.path.exists(output_dir):
            os.makedirs(output_dir)
        
        # 根据格式导出
        file_format = file_format.lower()
        
        if file_format in ['xlsx', 'xls']:
            with pd.ExcelWriter(output_path, engine='openpyxl') as writer:
                df.to_excel(writer, index=False, sheet_name="数据")
                
                # 调整列宽
                workbook = writer.book
                worksheet = writer.sheets["数据"]
                
                for column in worksheet.columns:
                    max_length = 0
                    column_letter = column[0].column_letter
                    
                    for cell in column:
                        try:
                            if len(str(cell.value)) > max_length:
                                max_length = len(str(cell.value))
                        except:
                            pass
                    
                    adjusted_width = min(max_length + 2, 50)
                    worksheet.column_dimensions[column_letter].width = adjusted_width
        
        elif file_format == 'csv':
            df.to_csv(output_path, index=False, encoding='utf-8-sig')
        
        else:
            raise ValueError(f"不支持的文件格式: {file_format}，支持的格式: xlsx, xls, csv")
        
        return output_path
    
    @classmethod
    def export_all_platforms_to_folder(cls,
                                         output_folder: str,
                                         count_per_platform: int = 10,
                                         file_format: str = "xlsx",
                                         platforms: Optional[List[str]] = None) -> Dict[str, str]:
        """
        将所有平台的模拟数据导出到文件夹
        
        Args:
            output_folder: 输出文件夹路径
            count_per_platform: 每个平台生成的数据条数
            file_format: 文件格式
            platforms: 指定要生成的平台列表
            
        Returns:
            Dict[str, str]: 平台名称到文件路径的映射
        """
        # 确保输出目录存在
        if not os.path.exists(output_folder):
            os.makedirs(output_folder)
        
        if platforms is None:
            platforms = cls.get_supported_platforms()
        
        result = {}
        timestamp = datetime.now().strftime("%Y%m%d")
        
        for platform in platforms:
            try:
                # 生成安全的文件名
                safe_platform_name = platform.replace(' ', '_').replace('/', '_')
                file_name = f"{safe_platform_name}_{timestamp}.{file_format}"
                output_path = os.path.join(output_folder, file_name)
                
                # 导出数据
                exported_path = cls.export_mock_data(
                    platform_name=platform,
                    output_path=output_path,
                    count=count_per_platform,
                    file_format=file_format
                )
                
                result[platform] = exported_path
                print(f"已生成 {platform} 模拟数据: {exported_path}")
                
            except Exception as e:
                print(f"生成 {platform} 模拟数据失败: {e}")
        
        return result
    
    @classmethod
    def print_platform_info(cls):
        """
        打印所有支持的平台信息
        """
        print("支持的平台列表:")
        for i, platform in enumerate(cls.get_supported_platforms(), 1):
            print(f"  {i}. {platform}")
