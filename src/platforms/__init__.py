import os
import sys

# 确保可以导入同级模块
current_dir = os.path.dirname(os.path.abspath(__file__))
src_dir = os.path.dirname(current_dir)
if src_dir not in sys.path:
    sys.path.insert(0, src_dir)

from platforms.base import BasePlatform, PlatformType
from platforms.wechat import WeChatPlatform
from platforms.zhihu import ZhihuPlatform
from platforms.weibo import WeiboPlatform
from platforms.toutiao import ToutiaoPlatform
from platforms.xiaohongshu import XiaohongshuPlatform
from platforms.douyin import DouyinPlatform

__all__ = [
    'BasePlatform',
    'PlatformType',
    'WeChatPlatform',
    'ZhihuPlatform',
    'WeiboPlatform',
    'ToutiaoPlatform',
    'XiaohongshuPlatform',
    'DouyinPlatform'
]
