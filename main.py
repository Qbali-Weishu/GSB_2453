#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
多平台内容数据合并工具
用于自动识别各平台导出文件，统一抽取核心字段，合并输出为标准格式汇总表
"""

import os
import sys
from datetime import datetime
from typing import Optional, List

import click

# 添加src目录到Python路径
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), 'src'))

from utils import PlatformRecognizer, DataProcessor, MockGenerator
from platforms.base import PlatformType


@click.group()
@click.version_option(version='1.0.0', prog_name='多平台内容数据合并工具')
def cli():
    """
    多平台内容数据合并工具
    
    用于自动识别各平台导出文件，统一抽取核心字段，合并输出为标准格式汇总表。
    
    支持的平台：微信公众号、知乎、微博、今日头条、小红书、抖音
    """
    pass


@cli.command()
@click.argument('input_folder', type=click.Path(exists=True, file_okay=False, dir_okay=True))
@click.option('-o', '--output', 'output_file', type=click.Path(), 
              help='输出文件路径（默认为输入文件夹下的data_summary_YYYYMMDD.xlsx）')
@click.option('-f', '--format', 'file_format', type=click.Choice(['xlsx', 'csv']), default='xlsx',
              help='输出文件格式（默认xlsx）')
@click.option('--no-deduplication', 'no_deduplication', is_flag=True,
              help='禁用自动去重功能')
@click.option('--verbose', '-v', is_flag=True, help='显示详细处理信息')
def process(input_folder: str, output_file: Optional[str], file_format: str, 
            no_deduplication: bool, verbose: bool):
    """
    处理文件夹中的数据文件，合并输出为汇总表
    
    INPUT_FOLDER: 包含多平台原始导出文件的文件夹路径
    """
    click.echo(f"开始处理文件夹: {input_folder}")
    click.echo(f"输出格式: {file_format}")
    click.echo("=" * 50)
    
    try:
        processor = DataProcessor()
        
        click.echo("正在读取并解析文件...")
        combined_df = processor.process_folder(input_folder)
        
        if verbose:
            click.echo(f"原始数据条数: {len(combined_df)}")
        
        if not no_deduplication:
            click.echo("正在去除重复数据...")
            deduplicated_df, removed_count = processor.remove_duplicates(combined_df)
            
            if verbose:
                if removed_count > 0:
                    click.echo(f"去除重复条目: {removed_count} 条")
                    click.echo(f"去重后数据条数: {len(deduplicated_df)}")
                else:
                    click.echo("未发现重复数据")
        else:
            deduplicated_df = combined_df
            if verbose:
                click.echo("已禁用去重功能")
        
        click.echo("正在生成平台统计...")
        platform_summary = processor.generate_platform_summary(deduplicated_df)
        
        if verbose:
            click.echo("\n平台统计概览:")
            click.echo(platform_summary.to_string(index=False))
        
        if output_file is None:
            timestamp = datetime.now().strftime("%Y%m%d")
            output_file = os.path.join(input_folder, f"data_summary_{timestamp}.{file_format}")
        
        output_dir = os.path.dirname(output_file)
        if output_dir and not os.path.exists(output_dir):
            os.makedirs(output_dir)
        
        click.echo(f"\n正在导出数据到: {output_file}")
        
        if file_format == 'xlsx':
            processor.export_to_excel(
                data_df=deduplicated_df,
                output_path=output_file,
                platform_summary=platform_summary,
                processing_summary=processor.processing_summary
            )
        else:
            processor.export_to_csv(
                data_df=deduplicated_df,
                output_path=output_file,
                platform_summary=platform_summary,
                processing_summary=processor.processing_summary
            )
        
        click.echo("=" * 50)
        click.echo(click.style("处理完成！", fg='green'))
        click.echo(f"输出文件: {output_file}")
        click.echo(f"总计数据: {len(deduplicated_df)} 条")
        if not no_deduplication and removed_count > 0:
            click.echo(f"去除重复: {removed_count} 条")
        
    except Exception as e:
        click.echo(click.style(f"处理失败: {str(e)}", fg='red'))
        sys.exit(1)


@cli.command()
@click.option('-o', '--output', 'output_folder', type=click.Path(file_okay=False, dir_okay=True),
              help='输出文件夹路径（默认为当前目录下的mock_data）')
@click.option('-p', '--platform', 'platforms', multiple=True,
              help='指定要生成的平台（可多次指定，不指定则生成所有平台）')
@click.option('-c', '--count', 'count_per_platform', type=int, default=10,
              help='每个平台生成的数据条数（默认10条）')
@click.option('-f', '--format', 'file_format', type=click.Choice(['xlsx', 'csv']), default='xlsx',
              help='输出文件格式（默认xlsx）')
@click.option('--list-platforms', 'list_platforms', is_flag=True,
              help='列出所有支持的平台名称')
def mock(output_folder: str, platforms: tuple, count_per_platform: int, 
         file_format: str, list_platforms: bool):
    """
    生成各平台的模拟数据，用于测试抽取逻辑
    
    示例：
      data-merger mock                    # 生成所有平台的模拟数据
      data-merger mock -p 微信公众号 -p 知乎  # 只生成微信公众号和知乎的数据
      data-merger mock -c 20 -f csv      # 每个平台生成20条数据，格式为csv
    """
    # 列出支持的平台
    if list_platforms:
        click.echo("支持的平台列表：")
        for i, platform in enumerate(MockGenerator.get_supported_platforms(), 1):
            click.echo(f"  {i}. {platform}")
        return
    
    # 确定输出文件夹
    if output_folder is None:
        output_folder = os.path.join(os.getcwd(), 'mock_data')
    
    click.echo(f"开始生成模拟数据...")
    click.echo(f"输出文件夹: {output_folder}")
    click.echo(f"每个平台数据条数: {count_per_platform}")
    click.echo(f"输出格式: {file_format}")
    click.echo("=" * 50)
    
    try:
        # 确定要生成的平台
        platform_list = list(platforms) if platforms else None
        
        if platform_list:
            click.echo(f"指定平台: {', '.join(platform_list)}")
        else:
            click.echo("生成所有平台的数据")
        
        # 生成并导出模拟数据
        result = MockGenerator.export_all_platforms_to_folder(
            output_folder=output_folder,
            count_per_platform=count_per_platform,
            file_format=file_format,
            platforms=platform_list
        )
        
        click.echo("=" * 50)
        click.echo(click.style("模拟数据生成完成！", fg='green'))
        click.echo(f"输出文件夹: {output_folder}")
        click.echo(f"生成文件数: {len(result)}")
        
        for platform, file_path in result.items():
            click.echo(f"  - {platform}: {file_path}")
        
    except Exception as e:
        click.echo(click.style(f"生成失败: {str(e)}", fg='red'))
        sys.exit(1)


@cli.command()
def platforms():
    """
    列出所有支持的平台
    """
    click.echo("当前支持的平台列表：")
    click.echo("-" * 40)
    
    supported = MockGenerator.get_supported_platforms()
    for i, platform in enumerate(supported, 1):
        click.echo(f"  {i}. {platform}")
    
    click.echo("-" * 40)
    click.echo(f"总计: {len(supported)} 个平台")


@cli.command()
@click.argument('file_path', type=click.Path(exists=True, file_okay=True, dir_okay=False))
@click.option('--show-data', 'show_data', is_flag=True, help='显示提取的数据')
def recognize(file_path: str, show_data: bool):
    """
    识别单个文件的平台来源
    
    FILE_PATH: 要识别的文件路径
    """
    click.echo(f"正在识别文件: {file_path}")
    
    try:
        # 识别平台
        recognizer = PlatformRecognizer()
        platform = recognizer.recognize_file(file_path)
        
        if platform:
            click.echo(click.style(f"识别成功！平台来源: {platform.platform_type.value}", fg='green'))
            
            if show_data:
                click.echo("\n正在提取数据...")
                df = recognizer._read_file(file_path)
                extracted = platform.extract(df)
                click.echo(f"\n提取到 {len(extracted)} 条数据:")
                click.echo(extracted.to_string(index=False))
        else:
            click.echo(click.style("无法识别平台来源", fg='yellow'))
            click.echo("提示：可以通过以下方式帮助识别：")
            click.echo("  1. 确保文件包含平台特有的列名")
            click.echo("  2. 在文件名中包含平台名称（如：微信公众号_202401.xlsx）")
            
    except Exception as e:
        click.echo(click.style(f"识别失败: {str(e)}", fg='red'))
        sys.exit(1)


if __name__ == '__main__':
    cli()
