#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
DataProcessor 单元测试
"""

import os
import sys
import unittest
import pandas as pd
import click
from datetime import datetime, timedelta

# 添加src目录到Python路径
current_dir = os.path.dirname(os.path.abspath(__file__))
src_dir = os.path.join(os.path.dirname(current_dir), 'src')
if src_dir not in sys.path:
    sys.path.insert(0, src_dir)

from utils.data_processor import DataProcessor
from utils.time_parser import TimeParser


class TestDataProcessor(unittest.TestCase):
    """DataProcessor 测试类"""
    
    def setUp(self):
        """测试前准备"""
        self.processor = DataProcessor()
    
    def test_remove_duplicates_no_duplicates(self):
        """测试没有重复数据的情况"""
        df = pd.DataFrame({
            "文章标题": ["文章1", "文章2", "文章3"],
            "发布时间": ["2024-01-15 10:00:00", "2024-01-15 11:00:00", "2024-01-16 10:00:00"],
            "阅读量": [1000, 2000, 3000],
            "点赞数": [100, 200, 300],
            "评论数": [50, 100, 150],
            "分享数": [30, 60, 90],
            "收藏数": [20, 40, 60],
            "平台来源": ["微博", "微博", "微博"],
            "文章链接": ["", "", ""]
        })
        
        result, removed = self.processor.remove_duplicates(df)
        
        self.assertEqual(len(result), 3)
        self.assertEqual(removed, 0)
    
    def test_remove_duplicates_with_duplicates_same_time(self):
        """测试相同时间的重复数据"""
        df = pd.DataFrame({
            "文章标题": ["文章1", "文章1", "文章2"],
            "发布时间": ["2024-01-15 10:00:00", "2024-01-15 10:00:00", "2024-01-15 11:00:00"],
            "阅读量": [1000, 1000, 2000],
            "点赞数": [100, 100, 200],
            "评论数": [50, 50, 100],
            "分享数": [30, 30, 60],
            "收藏数": [20, 20, 40],
            "平台来源": ["微博", "微博", "微博"],
            "文章链接": ["", "", ""]
        })
        
        result, removed = self.processor.remove_duplicates(df)
        
        self.assertEqual(len(result), 2)
        self.assertEqual(removed, 1)
    
    def test_remove_duplicates_with_duplicates_close_time(self):
        """测试24小时内的重复数据"""
        base_time = datetime(2024, 1, 15, 10, 0, 0)
        time1 = TimeParser.format(base_time)
        time2 = TimeParser.format(base_time + timedelta(hours=12))
        time3 = TimeParser.format(base_time + timedelta(hours=48))  # 超过24小时，与前两个都不重复
        
        df = pd.DataFrame({
            "文章标题": ["文章1", "文章1", "文章1", "文章2"],
            "发布时间": [time1, time2, time3, "2024-01-15 11:00:00"],
            "阅读量": [1000, 1000, 1000, 2000],
            "点赞数": [100, 100, 100, 200],
            "评论数": [50, 50, 50, 100],
            "分享数": [30, 30, 30, 60],
            "收藏数": [20, 20, 20, 40],
            "平台来源": ["微博", "微博", "微博", "微博"],
            "文章链接": ["", "", "", ""]
        })
        
        result, removed = self.processor.remove_duplicates(df)
        
        self.assertEqual(len(result), 3)
        self.assertEqual(removed, 1)
    
    def test_remove_duplicates_transitive_similarity(self):
        """测试传递相似度（连通分量算法）
        
        场景：A像B、B像C，但A不像C
        旧算法：C会单独留下
        新算法（连通分量）：A、B、C应该被分到同一组（通过传递性）
        
        测试数据：
        - A: "如何提升工作效率的10个技巧"
        - B: "如何提升工作效率的十个技巧"  (与A相似)
        - C: "如何提升工作效率的10个好方法"  (与B相似，与A可能不相似)
        """
        df = pd.DataFrame({
            "文章标题": [
                "如何提升工作效率的10个技巧",
                "如何提升工作效率的十个技巧",
                "如何提升工作效率的10个好方法",
                "完全不相关的另一篇文章"
            ],
            "发布时间": [
                "2024-01-15 10:00:00",
                "2024-01-15 11:00:00",
                "2024-01-15 12:00:00",
                "2024-01-16 10:00:00"
            ],
            "阅读量": [1000, 1500, 2000, 5000],
            "点赞数": [100, 150, 200, 500],
            "评论数": [50, 75, 100, 250],
            "分享数": [30, 45, 60, 150],
            "收藏数": [20, 30, 40, 100],
            "平台来源": ["微博", "微博", "微博", "微博"],
            "文章链接": ["", "", "", ""]
        })
        
        result, removed = self.processor.remove_duplicates(df)
        
        self.assertLess(len(result), len(df), "应该去除一些重复数据")
        
        unique_titles = result["文章标题"].unique()
        self.assertEqual(len(unique_titles), 2, 
                         "通过传递相似度，A、B、C应该被分到同一组，最终剩下2组（相似组 + 不相关文章）")
        
        click.echo(f"传递相似度测试通过！去除了 {removed} 条重复数据")
    
    def test_remove_duplicates_invalid_time(self):
        """测试时间解析失败的去重逻辑
        
        规则：
        1. 只有两边都能解析时间时才做24小时比较
        2. 时间解析失败的，同一相似组内只保留一条
        3. 不应该用相似度阈值来瞎判断时间解析失败的记录
        
        测试场景：
        - A: 有效时间 10:00，标题相似
        - B: 有效时间 11:00（与A在24小时内，应被去重）
        - C: 时间解析失败
        - D: 时间解析失败（与C标题相似，应被去重）
        """
        from utils.time_parser import TimeParser
        
        df = pd.DataFrame({
            "文章标题": [
                "如何提升工作效率的10个技巧",
                "如何提升工作效率的十个技巧",
                "如何提升工作效率的10个技巧",
                "如何提升工作效率的十个技巧"
            ],
            "发布时间": [
                "2024-01-15 10:00:00",
                "2024-01-15 11:00:00",
                TimeParser.PARSE_FAILED_MARKER,
                TimeParser.PARSE_FAILED_MARKER
            ],
            "阅读量": [1000, 1500, 2000, 2500],
            "点赞数": [100, 150, 200, 250],
            "评论数": [50, 75, 100, 125],
            "分享数": [30, 45, 60, 75],
            "收藏数": [20, 30, 40, 50],
            "平台来源": ["微博", "微博", "微博", "微博"],
            "文章链接": ["", "", "", ""]
        })
        
        result, removed = self.processor.remove_duplicates(df)
        
        self.assertEqual(len(result), 2, 
                         "应该剩下2条：1条有效时间（去重后）+ 1条时间解析失败（去重后）")
        
        valid_time_count = len(result[result["发布时间"] != TimeParser.PARSE_FAILED_MARKER])
        invalid_time_count = len(result[result["发布时间"] == TimeParser.PARSE_FAILED_MARKER])
        
        self.assertEqual(valid_time_count, 1, "有效时间应该只保留1条")
        self.assertEqual(invalid_time_count, 1, "时间解析失败的应该只保留1条")
        
        click.echo(f"时间解析失败去重测试通过！去除了 {removed} 条重复数据")
    
    def test_remove_duplicates_different_platforms(self):
        """测试不同平台的相同标题不被去重"""
        df = pd.DataFrame({
            "文章标题": ["文章1", "文章1", "文章2"],
            "发布时间": ["2024-01-15 10:00:00", "2024-01-15 10:00:00", "2024-01-15 11:00:00"],
            "阅读量": [1000, 1000, 2000],
            "点赞数": [100, 100, 200],
            "评论数": [50, 50, 100],
            "分享数": [30, 30, 60],
            "收藏数": [20, 20, 40],
            "平台来源": ["微博", "知乎", "微博"],
            "文章链接": ["", "", ""]
        })
        
        result, removed = self.processor.remove_duplicates(df)
        
        # 不同平台的相同标题不应被去重
        self.assertEqual(len(result), 3)
        self.assertEqual(removed, 0)
    
    def test_remove_duplicates_empty_dataframe(self):
        """测试空数据框"""
        df = pd.DataFrame()
        
        result, removed = self.processor.remove_duplicates(df)
        
        self.assertTrue(result.empty)
        self.assertEqual(removed, 0)
    
    def test_generate_platform_summary(self):
        """测试生成平台统计"""
        df = pd.DataFrame({
            "文章标题": ["文章1", "文章2", "文章3"],
            "发布时间": ["2024-01-15 10:00:00", "2024-01-15 11:00:00", "2024-01-16 10:00:00"],
            "阅读量": [1000, 2000, 3000],
            "点赞数": [100, 200, 300],
            "评论数": [50, 100, 150],
            "分享数": [30, 60, 90],
            "收藏数": [20, 40, 60],
            "平台来源": ["微博", "微博", "知乎"],
            "文章链接": ["", "", ""]
        })
        
        summary = self.processor.generate_platform_summary(df)
        
        # 检查是否包含总计行
        self.assertIn("总计", summary["平台来源"].values)
        
        # 检查统计数据
        # 微博：阅读量1000+2000=3000，文章数量2
        # 知乎：阅读量3000，文章数量1
        # 总计：阅读量6000，文章数量3
        
        # 找到微博的统计
        weibo_row = summary[summary["平台来源"] == "微博"]
        if not weibo_row.empty:
            self.assertEqual(weibo_row["总阅读量"].values[0], 3000)
            self.assertEqual(weibo_row["文章数量"].values[0], 2)
        
        # 找到总计行
        total_row = summary[summary["平台来源"] == "总计"]
        if not total_row.empty:
            self.assertEqual(total_row["总阅读量"].values[0], 6000)
            self.assertEqual(total_row["文章数量"].values[0], 3)
    
    def test_generate_platform_summary_empty_dataframe(self):
        """测试空数据框生成平台统计"""
        df = pd.DataFrame()
        
        summary = self.processor.generate_platform_summary(df)
        
        self.assertTrue(summary.empty)
    
    def test_standard_columns(self):
        """测试标准列名"""
        expected_columns = [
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
        
        self.assertEqual(self.processor.standard_columns, expected_columns)


if __name__ == '__main__':
    unittest.main()
