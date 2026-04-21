import os
import sys
import pandas as pd
import difflib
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
        "时间解析状态",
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
        1. 按标题相似度分组（连通分量算法）
        2. 同一组内：
           - 有有效时间的记录：按时间24小时窗口去重（只对两边都能解析的时间比较）
           - 无有效时间的记录：同一相似组内只保留一条
        
        Args:
            df: 原始数据框
            
        Returns:
            Tuple[pd.DataFrame, int]: (去重后的数据框, 去除的重复条数)
        """
        if df.empty:
            return df, 0
        
        original_count = len(df)
        df = df.copy()
        
        dedup_config = ConfigLoader.get_deduplication_config()
        time_window_hours = dedup_config.get("time_window_hours", 24)
        similarity_threshold = dedup_config.get("title_similarity_threshold", 0.8)
        
        def parse_time(time_str):
            if pd.isna(time_str) or time_str == "" or time_str == TimeParser.PARSE_FAILED_MARKER:
                return None
            return TimeParser.parse(str(time_str))
        
        df["__publish_dt__"] = df["发布时间"].apply(parse_time)
        df["__has_valid_time__"] = df["__publish_dt__"].notna()
        
        indices_to_keep = []
        
        for platform, platform_group in df.groupby("平台来源"):
            platform_df = platform_group.copy()
            titles = platform_df["文章标题"].tolist()
            indices = platform_df.index.tolist()
            
            grouped_indices = self._group_similar_titles(titles, indices, similarity_threshold)
            
            for group_indices in grouped_indices:
                if len(group_indices) == 1:
                    indices_to_keep.extend(group_indices)
                    continue
                
                group_df = platform_df.loc[group_indices].copy()
                
                valid_time_mask = group_df["__has_valid_time__"]
                valid_time_df = group_df[valid_time_mask].copy()
                invalid_time_df = group_df[~valid_time_mask].copy()
                
                kept_in_group = []
                
                if not valid_time_df.empty:
                    sorted_valid = valid_time_df.sort_values("__publish_dt__", ascending=False)
                    kept_valid = []
                    
                    for idx, row in sorted_valid.iterrows():
                        row_dt = row["__publish_dt__"]
                        
                        is_duplicate = False
                        for kept_idx in kept_valid:
                            kept_row = sorted_valid.loc[kept_idx]
                            kept_dt = kept_row["__publish_dt__"]
                            
                            time_diff_hours = abs(TimeParser.time_difference_hours(row_dt, kept_dt))
                            if time_diff_hours <= time_window_hours:
                                is_duplicate = True
                                break
                        
                        if not is_duplicate:
                            kept_valid.append(idx)
                    
                    kept_in_group.extend(kept_valid)
                
                if not invalid_time_df.empty:
                    first_invalid_idx = invalid_time_df.index[0]
                    kept_in_group.append(first_invalid_idx)
                
                indices_to_keep.extend(kept_in_group)
        
        indices_to_keep = sorted(list(set(indices_to_keep)))
        
        deduplicated_df = df.loc[indices_to_keep].copy()
        
        cols_to_drop = ["__publish_dt__", "__has_valid_time__"]
        for col in cols_to_drop:
            if col in deduplicated_df.columns:
                deduplicated_df = deduplicated_df.drop(columns=[col])
        
        removed_count = original_count - len(deduplicated_df)
        
        return deduplicated_df, removed_count
    
    def _group_similar_titles(self, titles: List[str], indices: List[int], 
                               threshold: float = 0.9) -> List[List[int]]:
        """
        根据标题相似度分组（使用连通分量算法处理传递相似度）
        
        连通分量算法：
        - 每个标题是图中的一个节点
        - 如果两个标题相似度 >= 阈值，添加一条边
        - 通过传递性找出所有连通分量（A→B→C 则 A、B、C 在同一组）
        
        Args:
            titles: 标题列表
            indices: 对应的索引列表
            threshold: 相似度阈值（0-1）
            
        Returns:
            List[List[int]]: 分组后的索引列表
        """
        if not titles:
            return []
        
        n = len(titles)
        
        parent = list(range(n))
        
        def find(u):
            while parent[u] != u:
                parent[u] = parent[parent[u]]
                u = parent[u]
            return u
        
        def union(u, v):
            u_root = find(u)
            v_root = find(v)
            if u_root != v_root:
                parent[v_root] = u_root
        
        normalized_titles = [str(t).lower() for t in titles]
        
        for i in range(n):
            for j in range(i + 1, n):
                if find(i) == find(j):
                    continue
                
                title_i = normalized_titles[i]
                title_j = normalized_titles[j]
                
                if title_i == title_j:
                    union(i, j)
                    continue
                
                if threshold < 1.0:
                    similarity = difflib.SequenceMatcher(None, title_i, title_j).ratio()
                    if similarity >= threshold:
                        union(i, j)
        
        groups = {}
        for i in range(n):
            root = find(i)
            if root not in groups:
                groups[root] = []
            groups[root].append(indices[i])
        
        return list(groups.values())
    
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
    
    def export_to_csv(self,
                      data_df: pd.DataFrame,
                      output_path: str,
                      platform_summary: Optional[pd.DataFrame] = None,
                      processing_summary: Optional[List[Dict[str, Any]]] = None) -> str:
        """
        导出数据到CSV文件（所有内容合并到一个文件）
        
        CSV 不支持多个 sheet，所以将所有内容追加到同一个文件中，
        使用空行分隔不同的数据块。
        
        Args:
            data_df: 标准数据框
            output_path: 输出文件路径
            platform_summary: 平台统计简表（可选）
            processing_summary: 处理摘要（可选）
            
        Returns:
            str: 输出文件路径
        """
        output_dir = os.path.dirname(output_path)
        if output_dir and not os.path.exists(output_dir):
            os.makedirs(output_dir)
        
        if not data_df.empty:
            try:
                data_df_sorted = data_df.sort_values(by="发布时间", ascending=False)
            except:
                data_df_sorted = data_df
            
            data_df_sorted.to_csv(output_path, index=False, encoding='utf-8-sig')
        else:
            data_df.to_csv(output_path, index=False, encoding='utf-8-sig')
        
        if platform_summary is not None and not platform_summary.empty:
            with open(output_path, 'a', encoding='utf-8-sig', newline='') as f:
                f.write('\n')
                f.write('===== 平台统计 =====\n')
            
            with open(output_path, 'a', encoding='utf-8-sig', newline='') as f:
                platform_summary.to_csv(f, index=False, header=True, encoding='utf-8-sig')
        
        if processing_summary:
            with open(output_path, 'a', encoding='utf-8-sig', newline='') as f:
                f.write('\n')
                f.write('===== 处理摘要 =====\n')
            
            summary_df = pd.DataFrame(processing_summary)
            with open(output_path, 'a', encoding='utf-8-sig', newline='') as f:
                summary_df.to_csv(f, index=False, header=True, encoding='utf-8-sig')
        
        return output_path
