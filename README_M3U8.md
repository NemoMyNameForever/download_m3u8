# M3U8 视频下载工具

这是一个用于下载 CCTV 网站 m3u8 格式视频的 Python 工具。

## 功能特点

- ✅ 自动从网页中提取 m3u8 视频链接
- ✅ 支持 CCTV 网站的视频下载
- ✅ 多线程并发下载，速度快
- ✅ 自动合并视频片段为完整 MP4 文件
- ✅ 自动清理临时文件
- ✅ 支持断点重试

## 安装依赖

```bash
pip install -r requirements_m3u8.txt
```

或者直接安装：

```bash
pip install requests
```

## 使用方法

### 方法 1: 直接运行（已配置默认 URL）

```bash
python download_m3u8.py
```

### 方法 2: 在代码中自定义使用

```python
from download_m3u8 import M3U8Downloader

# 创建下载器
downloader = M3U8Downloader(output_dir="downloads")

# 下载视频
downloader.download_video(
    page_url="https://tv.cctv.cn/2026/01/11/VIDEXCCeBJevMTBlnaysF4mn260111.shtml",
    output_filename="我的视频.mp4"
)
```

### 方法 3: 如果自动提取失败，使用其他工具

如果脚本无法自动提取视频链接，推荐使用专业工具：

**使用 yt-dlp（推荐）：**

```bash
# 安装 yt-dlp
pip install yt-dlp

# 下载视频
yt-dlp "https://tv.cctv.cn/2026/01/11/VIDEXCCeBJevMTBlnaysF4mn260111.shtml"
```

**使用 ffmpeg（如果已知 m3u8 链接）：**

```bash
ffmpeg -i "https://example.com/video.m3u8" -c copy output.mp4
```

## 工作原理

1. **提取链接**：访问网页，使用正则表达式提取 m3u8 视频链接
2. **解析播放列表**：下载并解析 m3u8 文件，获取所有视频片段（.ts 文件）
3. **并发下载**：使用线程池并发下载所有 ts 片段（默认 10 个并发）
4. **合并视频**：按顺序合并所有 ts 片段为完整的 MP4 文件
5. **清理临时文件**：删除下载的 ts 片段

## 注意事项

1. **版权**：请仅下载有合法权限的视频内容
2. **网络**：需要稳定的网络连接，建议在网络良好时下载
3. **存储空间**：确保有足够的磁盘空间（视频可能较大）
4. **反爬虫**：某些网站可能有反爬虫机制，如遇问题请使用专业工具如 yt-dlp

## 输出目录

- 默认下载到 `downloads` 文件夹
- 临时文件存储在 `downloads/temp_ts` 文件夹（下载完成后自动清理）

## 故障排除

### 问题 1: 无法找到视频链接

**解决方案：**
1. 使用浏览器打开视频页面
2. 按 F12 打开开发者工具
3. 切换到 Network（网络）标签
4. 刷新页面并播放视频
5. 在筛选框中输入 `.m3u8` 查找 m3u8 文件
6. 复制 m3u8 URL，直接使用 ffmpeg 或 yt-dlp 下载

### 问题 2: 下载速度慢

可以调整并发数量，在代码中修改：

```python
with ThreadPoolExecutor(max_workers=20) as executor:  # 增加并发数
```

### 问题 3: 视频无法播放

合并后的视频如果无法播放，可以使用 ffmpeg 重新编码：

```bash
ffmpeg -i input.mp4 -c:v libx264 -c:a aac output.mp4
```

## 许可

本工具仅供学习和研究使用，请遵守相关法律法规和网站使用条款。
