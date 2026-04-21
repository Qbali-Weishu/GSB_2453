import os
import sys
import pandas as pd
from typing import List, Dict, Any, Optional, Tuple
from datetime import datetime

# 确保可以导入同级和上级模块
src_dir = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if src_dir not in sys.path:
    sys.path.insert(0, src_dir)

from platforms.base import BasePlatform
from utils.platform_recognizer import PlatformRecognizer
from utils.time_parser import TimeParser
from utils.config_loader import ConfigLoader


class DataProcessor:
    """
    数据处理器
    负责数据的合并、去重、汇总等操作
    """
    
    # 标准输出列名
    standard_columns = [
        "文章标题",
        "发布时间",
        "阅读量",
        "点赞数",
        "评论数",
        "分享数",
        "收藏数",
        "平台来源",
        "文章链接"
    ]
    
    def __init__(self):
        self.recognizer = PlatformRecognizer()
    
    def process_folder(self, folder_path: str) -> pd.DataFrame:
        """
        处理文件夹中的所有数据文件
        
        Args:
            folder_path: 文件夹路径
            
        Returns:
            pd.DataFrame: 合并后的标准数据框
        """
        if not os.path.exists(folder_path):
            raise FileNotFoundError(f"文件夹不存在: {folder_path}")
        
        # 获取文件夹中的所有支持的文件
        supported_extensions = ['.csv', '.xlsx', '.xls']
        data_files = []
        
        for file_name in os.listdir(folder_path):
            file_path = os.path.join(folder_path, file_name)
            if os.path.isfile(file_path):
                file_ext = os.path.splitext(file_name)[1].lower()
                if file_ext in supported_extensions:
                    data_files.append(file_path)
        
        if not data_files:
            raise ValueError(f"文件夹中没有找到支持的数据文件: {folder_path}")
        
        # 处理每个文件
        all_data = []
        processing_summary = []
        
        for file_path in data_files:
            try:
                # 识别平台
                platform = self.recognizer.recognize_file(file_path)
                
                if platform is None:
                    processing_summary.append({
                        "文件": file_path,
                        "状态": "跳过",
                        "原因": "无法识别平台来源"
                    })
                    continue
                
                # 读取并抽取数据
                df = self.recognizer._read_file(file_path)
                extracted_df = platform.extract(df)
                
                # 添加到结果中
                all_data.append(extracted_df)
                
                processing_summary.append({
                    "文件": file_path,
                    "平台": platform.platform_type.value,
                    "状态": "成功",
                    "数据条数": len(extracted_df)
                })
                
            except Exception as e:
                processing_summary.append({
                    "文件": file_path,
                    "状态": "失败",
                    "原因": str(e)
                })
        
        # 合并所有数据
        if not all_data:
            raise ValueError("没有成功处理任何数据文件")
        
        combined_df = pd.concat(all_data, ignore_index=True)
        
        # 保存处理摘要
        self.processing_summary = processing_summary
        
        return combined_df
    
    def remove_duplicates(self, df: pd.DataFrame) -> Tuple[pd.DataFrame, int]:
        """
        去除重复数据
        
        去重规则：
        1. 相同文章标题 + 相同平台来源 + 发布时间在24小时内视为重复
        2. 使用datetime精确计算时间差，而不是简单的字符串比较
        
        Args:
            df: 原始数据框
            
        Returns:
            Tuple[pd.DataFrame, int]: (去重后的数据框, 去除的重复条数)
        """
        if df.empty:
            return df, 0
        
        original_count = len(df)
        df = df.copy()
        
        # 获取去重配置
        dedup_config = ConfigLoader.get_deduplication_config()
        time_window_hours = dedup_config.get("time_window_hours", 24)
        
        # 第一步：解析发布时间为datetime对象
        def parse_time(time_str):
            if pd.isna(time_str) or time_str == "":
                return None
            return TimeParser.parse(str(time_str))
        
        df["__publish_dt__"] = df["发布时间"].apply(parse_time)
        
        # 记录要保留的索引
        indices_to_keep = []
        processed_groups = set()
        
        # 按平台和标题分组
        for (platform, title), group in df.groupby(["平台来源", "文章标题"]):
            if len(group) == 1:
                # 只有一条数据，直接保留
                indices_to_keep.extend(group.index.tolist())
                continue
            
            # 多条数据，需要检查时间差
            sorted_group = group.sort_values("__publish_dt__", ascending=False)
            kept_indices = []
            
            for idx, row in sorted_group.iterrows():
                row_dt = row["__publish_dt__"]
                
                # 检查是否与已保留的条目重复
                is_duplicate = False
                for kept_idx in kept_indices:
                    kept_row = sorted_group.loc[kept_idx]
                    kept_dt = kept_row["__publish_dt__"]
                    
                    # 如果两个时间都能解析，计算时间差
                    if row_dt is not None and kept_dt is not None:
                        # 计算时间差（小时）
                        time_diff_hours = abs(TimeParser.time_difference_hours(row_dt, kept_dt))
                        if time_diff_hours <= time_window_hours:
                            is_duplicate = True
                            break
                    else:
                        # 如果有一个时间无法解析，使用标题和平台作为判断
                        is_duplicate = True
                        break
                
                if not is_duplicate:
                    kept_indices.append(idx)
            
            indices_to_keep.extend(kept_indices)
        
        # 按原始顺序排序
        indices_to_keep.sort()
        
        # 构建去重后的数据框
        deduplicated_df = df.loc[indices_to_keep].copy()
        
        # 移除辅助列
        if "__publish_dt__" in deduplicated_df.columns:
            deduplicated_df = deduplicated_df.drop(columns=["__publish_dt__"])
        
        # 计算去除的重复条数
        removed_count = original_count - len(deduplicated_df)
        
        return deduplicated_df, removed_count
    
    def generate_platform_summary(self, df: pd.DataFrame) -> pd.DataFrame:
        """
        生成按平台分组的阅读量占比简表
        
        Args:
            df: 标准数据框
            
        Returns:
            pd.DataFrame: 平台统计简表
        """
        if df.empty:
            return pd.DataFrame()
        
        # 按平台分组统计
        platform_stats = df.groupby("平台来源").agg({
            "阅读量": ["sum", "mean", "count"],
            "点赞数": "sum",
            "评论数": "sum",
            "分享数": "sum",
            "收藏数": "sum"
        }).reset_index()
        
        # 重命名列
        platform_stats.columns = [
            "平台来源",
            "总阅读量",
            "平均阅读量",
            "文章数量",
            "总点赞数",
            "总评论数",
            "总分享数",
            "总收藏数"
        ]
        
        # 计算阅读量占比
        total_read = platform_stats["总阅读量"].sum()
        if total_read > 0:
            platform_stats["阅读量占比"] = platform_stats["总阅读量"] / total_read
            platform_stats["阅读量占比"] = platform_stats["阅读量占比"].apply(lambda x: f"{x:.2%}")
        else:
            platform_stats["阅读量占比"] = "0.00%"
        
        # 按总阅读量降序排列
        platform_stats = platform_stats.sort_values(by="总阅读量", ascending=False)
        
        # 添加总计行
        total_row = {
            "平台来源": "总计",
            "总阅读量": platform_stats["总阅读量"].sum(),
            "平均阅读量": platform_stats["总阅读量"].sum() / platform_stats["文章数量"].sum() if platform_stats["文章数量"].sum() > 0 else 0,
            "文章数量": platform_stats["文章数量"].sum(),
            "总点赞数": platform_stats["总点赞数"].sum(),
            "总评论数": platform_stats["总评论数"].sum(),
            "总分享数": platform_stats["总分享数"].sum(),
            "总收藏数": platform_stats["总收藏数"].sum(),
            "阅读量占比": "100.00%"
        }
        
        platform_stats = pd.concat([platform_stats, pd.DataFrame([total_row])], ignore_index=True)
        
        return platform_stats
    
    def export_to_excel(self, 
                         data_df: pd.DataFrame, 
                         output_path: str,
                         platform_summary: Optional[pd.DataFrame] = None,
                         processing_summary: Optional[List[Dict[str, Any]]] = None) -> str:
        """
        导出数据到Excel文件
        
        Args:
            data_df: 标准数据框
            output_path: 输出文件路径
            platform_summary: 平台统计简表（可选）
            processing_summary: 处理摘要（可选）
            
        Returns:
            str: 输出文件路径
        """
        # 确保输出目录存在
        output_dir = os.path.dirname(output_path)
        if output_dir and not os.path.exists(output_dir):
            os.makedirs(output_dir)
        
        # 使用pandas的ExcelWriter写入多个工作表
        with pd.ExcelWriter(output_path, engine='openpyxl') as writer:
            # 写入主数据表
            if not data_df.empty:
                # 对数据进行排序（按发布时间降序）
                try:
                    data_df_sorted = data_df.sort_values(by="发布时间", ascending=False)
                except:
                    data_df_sorted = data_df
                
                data_df_sorted.to_excel(writer, sheet_name="数据汇总", index=False)
                
                # 调整列宽
                workbook = writer.book
                worksheet = writer.sheets["数据汇总"]
                
                # 简单的列宽调整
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
            
            # 写入平台统计简表
            if platform_summary is not None and not platform_summary.empty:
                platform_summary.to_excel(writer, sheet_name="平台统计", index=False)
                
                # 调整列宽
                worksheet = writer.sheets["平台统计"]
                for column in worksheet.columns:
                    max_length = 0
                    column_letter = column[0].column_letter
                    
                    for cell in column:
                        try:
                            if len(str(cell.value)) > max_length:
                                max_length = len(str(cell.value))
                        except:
                            pass
                    
                    adjusted_width = min(max_length + 2, 30)
                    worksheet.column_dimensions[column_letter].width = adjusted_width
            
            # 写入处理摘要
            if processing_summary:
                summary_df = pd.DataFrame(processing_summary)
                summary_df.to_excel(writer, sheet_name="处理摘要", index=False)
                
                # 调整列宽
                worksheet = writer.sheets["处理摘要"]
                for column in worksheet.columns:
                    max_length = 0
                    column_letter = column[0].column_letter
                    
                    for cell in column:
                        try:
                            if len(str(cell.value)) > max_length:
                                max_length = len(str(cell.value))
                        except:
                            pass
                    
                    adjusted_width = min(max_length + 2, 40)
                    worksheet.column_dimensions[column_letter].width = adjusted_width
        
        return output_path
