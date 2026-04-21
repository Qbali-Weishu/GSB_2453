#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
端到端测试
测试完整流程：mock生成数据 -> process处理 -> 检查输出
"""

import os
import sys
import unittest
import shutil
import tempfile
import click
from datetime import datetime

current_dir = os.path.dirname(os.path.abspath(__file__))
src_dir = os.path.join(os.path.dirname(current_dir), 'src')
if src_dir not in sys.path:
    sys.path.insert(0, src_dir)

from utils.mock_generator import MockGenerator
from utils.data_processor import DataProcessor


class TestEndToEnd(unittest.TestCase):
    """端到端测试类"""
    
    def setUp(self):
        """测试前准备"""
        self.temp_dir = tempfile.mkdtemp(prefix='test_e2e_')
        self.mock_dir = os.path.join(self.temp_dir, 'mock_data')
        self.output_dir = os.path.join(self.temp_dir, 'output')
        os.makedirs(self.mock_dir, exist_ok=True)
        os.makedirs(self.output_dir, exist_ok=True)
    
    def tearDown(self):
        """测试后清理"""
        if os.path.exists(self.temp_dir):
            shutil.rmtree(self.temp_dir)
    
    def test_full_flow_mock_and_process_xlsx(self):
        """测试完整流程：生成mock数据 -> process处理（xlsx格式）"""
        click.echo(f"生成模拟数据到: {self.mock_dir}")
        
        result = MockGenerator.export_all_platforms_to_folder(
            output_folder=self.mock_dir,
            count_per_platform=5,
            file_format='xlsx',
            platforms=None
        )
        
        self.assertGreater(len(result), 0, "应该生成至少一个平台的数据")
        
        for platform, file_path in result.items():
            self.assertTrue(os.path.exists(file_path), f"{platform} 数据文件应该存在")
        
        click.echo("处理生成的数据...")
        
        processor = DataProcessor()
        combined_df = processor.process_folder(self.mock_dir)
        
        self.assertGreater(len(combined_df), 0, "处理后应该有数据")
        self.assertIn("平台来源", combined_df.columns)
        self.assertIn("阅读量", combined_df.columns)
        self.assertIn("发布时间", combined_df.columns)
        
        deduplicated_df, removed_count = processor.remove_duplicates(combined_df)
        
        platform_summary = processor.generate_platform_summary(deduplicated_df)
        
        self.assertIn("平台来源", platform_summary.columns)
        self.assertIn("总阅读量", platform_summary.columns)
        self.assertIn("阅读量占比", platform_summary.columns)
        
        timestamp = datetime.now().strftime("%Y%m%d")
        output_path = os.path.join(self.output_dir, f"data_summary_{timestamp}.xlsx")
        
        processor.export_to_excel(
            data_df=deduplicated_df,
            output_path=output_path,
            platform_summary=platform_summary,
            processing_summary=processor.processing_summary
        )
        
        self.assertTrue(os.path.exists(output_path), "输出的Excel文件应该存在")
        
        import pandas as pd
        result_df = pd.read_excel(output_path, sheet_name="数据汇总")
        
        self.assertEqual(len(result_df), len(deduplicated_df), "数据条数应该一致")
        
        for col in processor.standard_columns:
            self.assertIn(col, result_df.columns, f"标准列 {col} 应该存在")
        
        click.echo("端到端测试（xlsx格式）通过！")
    
    def test_full_flow_mock_and_process_csv(self):
        """测试完整流程：生成mock数据 -> process处理（csv格式）"""
        click.echo(f"生成模拟数据到: {self.mock_dir}")
        
        result = MockGenerator.export_all_platforms_to_folder(
            output_folder=self.mock_dir,
            count_per_platform=3,
            file_format='csv',
            platforms=None
        )
        
        self.assertGreater(len(result), 0, "应该生成至少一个平台的数据")
        
        click.echo("处理生成的数据...")
        
        processor = DataProcessor()
        combined_df = processor.process_folder(self.mock_dir)
        
        self.assertGreater(len(combined_df), 0, "处理后应该有数据")
        
        deduplicated_df, removed_count = processor.remove_duplicates(combined_df)
        platform_summary = processor.generate_platform_summary(deduplicated_df)
        
        timestamp = datetime.now().strftime("%Y%m%d")
        output_path = os.path.join(self.output_dir, f"data_summary_{timestamp}.csv")
        
        processor.export_to_csv(
            data_df=deduplicated_df,
            output_path=output_path,
            platform_summary=platform_summary,
            processing_summary=processor.processing_summary
        )
        
        self.assertTrue(os.path.exists(output_path), "输出的CSV文件应该存在")
        
        with open(output_path, 'r', encoding='utf-8-sig') as f:
            content = f.read()
        
        self.assertIn("===== 平台统计 =====", content, "CSV文件应该包含平台统计部分")
        self.assertIn("===== 处理摘要 =====", content, "CSV文件应该包含处理摘要部分")
        
        import pandas as pd
        lines = content.split('\n')
        main_data_lines = []
        for line in lines:
            if line.startswith('====='):
                break
            if line.strip():
                main_data_lines.append(line)
        
        if len(main_data_lines) > 0:
            from io import StringIO
            main_data_csv = '\n'.join(main_data_lines)
            result_df = pd.read_csv(StringIO(main_data_csv), encoding='utf-8-sig')
            
            self.assertGreater(len(result_df), 0, "主数据应该有内容")
            
            for col in processor.standard_columns:
                self.assertIn(col, result_df.columns, f"标准列 {col} 应该存在")
        
        click.echo("端到端测试（csv格式）通过！")
    
    def test_specific_platforms(self):
        """测试指定平台的完整流程"""
        test_platforms = ["微信公众号", "知乎", "微博"]
        
        click.echo(f"生成指定平台的模拟数据: {test_platforms}")
        
        result = MockGenerator.export_all_platforms_to_folder(
            output_folder=self.mock_dir,
            count_per_platform=3,
            file_format='xlsx',
            platforms=test_platforms
        )
        
        self.assertEqual(len(result), len(test_platforms), "应该生成指定数量的平台数据")
        
        processor = DataProcessor()
        combined_df = processor.process_folder(self.mock_dir)
        
        platforms_found = combined_df["平台来源"].unique()
        self.assertEqual(len(platforms_found), len(test_platforms), "应该包含所有指定的平台")
        
        for platform in test_platforms:
            self.assertIn(platform, platforms_found, f"应该包含平台 {platform}")
        
        click.echo("指定平台测试通过！")
    
    def test_time_parsing_fallback(self):
        """测试时间解析失败时的回退机制"""
        import pandas as pd
        
        df = pd.DataFrame({
            "微博内容": ["测试内容1", "测试内容2", "测试内容3"],
            "发布时间": ["2024-01-15 10:00:00", "", "无效时间格式"],
            "阅读量": [1000, 2000, 3000],
            "点赞数": [100, 200, 300],
            "评论数": [50, 100, 150],
            "转发数": [30, 60, 90],
            "收藏数": [20, 40, 60]
        })
        
        test_file = os.path.join(self.mock_dir, "weibo_test.xlsx")
        df.to_excel(test_file, index=False)
        
        processor = DataProcessor()
        combined_df = processor.process_folder(self.mock_dir)
        
        self.assertEqual(len(combined_df), 3, "所有数据都应该被保留，时间解析失败不应删除数据")
        
        from utils.time_parser import TimeParser
        
        for idx, row in combined_df.iterrows():
            publish_time = row["发布时间"]
            self.assertIsNotNone(publish_time)
            self.assertNotEqual(publish_time, "", "时间应该有值")
            
            if idx == 0:
                self.assertEqual(publish_time, "2024-01-15 10:00:00", "有效时间应该正确解析")
            else:
                self.assertEqual(publish_time, TimeParser.PARSE_FAILED_MARKER, 
                                 f"无效时间应该使用默认标记，实际值: {publish_time}")
        
        click.echo("时间解析回退测试通过！")
    
    def test_title_similarity_deduplication(self):
        """测试标题相似度去重"""
        import pandas as pd
        
        df = pd.DataFrame({
            "文章标题": [
                "如何提升工作效率的10个技巧",
                "如何提升工作效率的十个技巧",
                "完全不同的另一篇文章",
                "如何提升工作效率的10个技巧"
            ],
            "发布时间": [
                "2024-01-15 10:00:00",
                "2024-01-15 11:00:00",
                "2024-01-15 12:00:00",
                "2024-01-16 10:00:00"
            ],
            "阅读量": [1000, 1500, 2000, 3000],
            "点赞数": [100, 150, 200, 300],
            "评论数": [50, 75, 100, 150],
            "分享数": [30, 45, 60, 90],
            "收藏数": [20, 30, 40, 60],
            "平台来源": ["微博", "微博", "微博", "微博"],
            "文章链接": ["", "", "", ""]
        })
        
        processor = DataProcessor()
        deduplicated_df, removed_count = processor.remove_duplicates(df)
        
        self.assertLess(len(deduplicated_df), len(df), "应该去除一些重复数据")
        
        unique_titles = deduplicated_df["文章标题"].unique()
        self.assertEqual(len(unique_titles), 2, "应该剩下两个不同的标题组")
        
        click.echo(f"标题相似度去重测试通过！去除了 {removed_count} 条重复数据")


if __name__ == '__main__':
    unittest.main()
