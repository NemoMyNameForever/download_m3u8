#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
CCTV M3U8 视频下载工具
支持从 CCTV 网站下载 m3u8 格式的视频
"""

import re
import os
import sys
import time
import requests
from pathlib import Path
from urllib.parse import urljoin, urlparse
from concurrent.futures import ThreadPoolExecutor, as_completed
from typing import Optional, List


class M3U8Downloader:
    """M3U8 视频下载器"""
    
    def __init__(self, output_dir: str = "downloads"):
        self.output_dir = Path(output_dir)
        self.output_dir.mkdir(exist_ok=True)
        self.session = requests.Session()
        self.session.headers.update({
            'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36',
            'Referer': 'https://tv.cctv.cn/',
            'Accept': '*/*',
        })
    
    def get_m3u8_url_from_page(self, page_url: str) -> Optional[str]:
        """从网页中提取 m3u8 链接"""
        print(f"正在访问页面: {page_url}")
        
        try:
            response = self.session.get(page_url, timeout=30)
            response.raise_for_status()
            html_content = response.text
            
            # CCTV 网站通常在 JavaScript 变量中包含视频信息
            # 尝试多种模式匹配
            patterns = [
                r'"url"\s*:\s*"([^"]*\.m3u8[^"]*)"',
                r'"hls_url"\s*:\s*"([^"]*\.m3u8[^"]*)"',
                r'"m3u8_url"\s*:\s*"([^"]*\.m3u8[^"]*)"',
                r'https?://[^\s<>"]+?\.m3u8[^\s<>"]*',
                r'video_url["\']?\s*[:=]\s*["\']([^"\']*\.m3u8[^"\']*)',
            ]
            
            for pattern in patterns:
                matches = re.findall(pattern, html_content, re.IGNORECASE)
                if matches:
                    m3u8_url = matches[0]
                    # 处理转义字符
                    m3u8_url = m3u8_url.replace('\\/', '/')
                    print(f"找到 m3u8 链接: {m3u8_url}")
                    return m3u8_url
            
            # 尝试查找 guid（CCTV 特有）
            guid_match = re.search(r'var\s+guid\s*=\s*["\']([^"\']+)["\']', html_content)
            if guid_match:
                guid = guid_match.group(1)
                print(f"找到视频 GUID: {guid}")
                # CCTV API 获取视频信息
                api_url = f"https://vdn.apps.cntv.cn/api/getHttpVideoInfo.do?pid={guid}"
                return self.get_m3u8_from_api(api_url)
            
            print("警告: 未能从页面中找到 m3u8 链接")
            print("尝试查找更多视频信息...")
            
            # 查找可能的视频 ID
            video_id_match = re.search(r'VIDE[a-zA-Z0-9]+', page_url)
            if video_id_match:
                video_id = video_id_match.group(0)
                print(f"找到视频 ID: {video_id}")
                api_url = f"https://vdn.apps.cntv.cn/api/getHttpVideoInfo.do?pid={video_id}"
                return self.get_m3u8_from_api(api_url)
            
            return None
            
        except Exception as e:
            print(f"获取页面失败: {e}")
            return None
    
    def get_m3u8_from_api(self, api_url: str) -> Optional[str]:
        """从 CCTV API 获取 m3u8 链接"""
        try:
            print(f"正在访问 API: {api_url}")
            response = self.session.get(api_url, timeout=30)
            response.raise_for_status()
            data = response.json()
            
            # 尝试从 API 响应中提取 m3u8 链接
            if 'hls_url' in data:
                return data['hls_url']
            elif 'video' in data and isinstance(data['video'], dict):
                chapters = data['video'].get('chapters7', []) or data['video'].get('chapters', [])
                if chapters and len(chapters) > 0:
                    return chapters[0].get('url')
            
            print("API 响应中未找到视频链接")
            return None
            
        except Exception as e:
            print(f"访问 API 失败: {e}")
            return None
    
    def download_m3u8_content(self, m3u8_url: str) -> Optional[str]:
        """下载 m3u8 文件内容"""
        try:
            print(f"正在下载 m3u8 文件: {m3u8_url}")
            response = self.session.get(m3u8_url, timeout=30)
            response.raise_for_status()
            return response.text
        except Exception as e:
            print(f"下载 m3u8 文件失败: {e}")
            return None
    
    def parse_m3u8(self, m3u8_content: str, base_url: str) -> List[str]:
        """解析 m3u8 文件，获取 ts 文件列表"""
        ts_urls = []
        lines = m3u8_content.strip().split('\n')
        
        for line in lines:
            line = line.strip()
            # 跳过注释和空行
            if not line or line.startswith('#'):
                # 检查是否是嵌套的 m3u8
                if line.startswith('#EXT-X-STREAM-INF'):
                    continue
                continue
            
            # 如果是相对路径，转换为绝对路径
            if not line.startswith('http'):
                line = urljoin(base_url, line)
            
            ts_urls.append(line)
        
        return ts_urls
    
    def download_ts_file(self, ts_url: str, output_path: Path, retry: int = 3) -> bool:
        """下载单个 ts 文件"""
        for attempt in range(retry):
            try:
                response = self.session.get(ts_url, timeout=30)
                response.raise_for_status()
                
                with open(output_path, 'wb') as f:
                    f.write(response.content)
                return True
                
            except Exception as e:
                if attempt < retry - 1:
                    time.sleep(1)
                    continue
                else:
                    print(f"下载失败 {ts_url}: {e}")
                    return False
        return False
    
    def download_video(self, page_url: str, output_filename: Optional[str] = None):
        """下载视频主函数"""
        print("=" * 60)
        print("M3U8 视频下载工具")
        print("=" * 60)
        
        # 1. 获取 m3u8 链接
        m3u8_url = self.get_m3u8_url_from_page(page_url)
        
        if not m3u8_url:
            print("\n❌ 无法找到视频链接，可能需要手动提取或使用其他工具")
            print("\n建议：")
            print("1. 使用浏览器开发者工具 (F12) 的 Network 标签查找 .m3u8 文件")
            print("2. 或使用 yt-dlp 工具: yt-dlp " + page_url)
            return False
        
        # 2. 下载 m3u8 文件
        m3u8_content = self.download_m3u8_content(m3u8_url)
        if not m3u8_content:
            return False
        
        # 3. 检查是否是主播放列表（包含多个子播放列表）
        if '#EXT-X-STREAM-INF' in m3u8_content:
            print("检测到主播放列表，正在获取最高质量的视频流...")
            # 解析子播放列表
            sub_playlists = self.parse_m3u8(m3u8_content, m3u8_url)
            if sub_playlists:
                # 选择第一个（通常是最高质量）
                m3u8_url = sub_playlists[0]
                print(f"选择视频流: {m3u8_url}")
                m3u8_content = self.download_m3u8_content(m3u8_url)
                if not m3u8_content:
                    return False
        
        # 4. 解析 ts 文件列表
        base_url = m3u8_url.rsplit('/', 1)[0] + '/'
        ts_urls = self.parse_m3u8(m3u8_content, base_url)
        
        if not ts_urls:
            print("未找到视频片段")
            return False
        
        print(f"\n找到 {len(ts_urls)} 个视频片段")
        
        # 5. 创建临时目录
        temp_dir = self.output_dir / "temp_ts"
        temp_dir.mkdir(exist_ok=True)
        
        # 6. 下载所有 ts 文件
        print("\n开始下载视频片段...")
        downloaded_files = []
        
        with ThreadPoolExecutor(max_workers=10) as executor:
            futures = {}
            for i, ts_url in enumerate(ts_urls):
                output_path = temp_dir / f"segment_{i:05d}.ts"
                future = executor.submit(self.download_ts_file, ts_url, output_path)
                futures[future] = (i, output_path)
            
            completed = 0
            for future in as_completed(futures):
                i, output_path = futures[future]
                if future.result():
                    downloaded_files.append((i, output_path))
                    completed += 1
                    print(f"进度: {completed}/{len(ts_urls)} ({completed*100//len(ts_urls)}%)", end='\r')
        
        print(f"\n已下载 {len(downloaded_files)}/{len(ts_urls)} 个片段")
        
        if len(downloaded_files) == 0:
            print("没有成功下载任何片段")
            return False
        
        # 7. 合并 ts 文件
        downloaded_files.sort(key=lambda x: x[0])  # 按序号排序
        
        if not output_filename:
            # 从 URL 或页面提取文件名
            output_filename = "video_" + str(int(time.time())) + ".mp4"
        
        if not output_filename.endswith('.mp4'):
            output_filename += '.mp4'
        
        output_path = self.output_dir / output_filename
        
        print(f"\n正在合并视频文件到: {output_path}")
        
        try:
            with open(output_path, 'wb') as outfile:
                for i, ts_file in downloaded_files:
                    with open(ts_file, 'rb') as infile:
                        outfile.write(infile.read())
            
            print(f"\n✅ 视频下载完成: {output_path}")
            print(f"文件大小: {output_path.stat().st_size / 1024 / 1024:.2f} MB")
            
            # 8. 清理临时文件
            print("\n清理临时文件...")
            for i, ts_file in downloaded_files:
                try:
                    ts_file.unlink()
                except:
                    pass
            
            try:
                temp_dir.rmdir()
            except:
                pass
            
            return True
            
        except Exception as e:
            print(f"\n合并视频失败: {e}")
            return False


def main():
    """主函数"""
    # CCTV 视频页面 URL
    url = "https://tv.cctv.cn/2026/01/11/VIDEXCCeBJevMTBlnaysF4mn260111.shtml"
    
    # 创建下载器
    downloader = M3U8Downloader(output_dir="downloads")
    
    # 下载视频
    success = downloader.download_video(
        page_url=url,
        output_filename="一步不停歇_半步不退让_第1集.mp4"
    )
    
    if success:
        print("\n" + "=" * 60)
        print("下载完成！")
        print("=" * 60)
    else:
        print("\n" + "=" * 60)
        print("下载失败！请检查网络连接或尝试其他方法")
        print("=" * 60)
        sys.exit(1)


if __name__ == "__main__":
    main()
