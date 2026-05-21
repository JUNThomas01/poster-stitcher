# 迷你海报拼接器

一个极简的桌面工具：拖入多张图片 → 自动拼接成长图 → 一键导出。

## 功能

- 拖拽图片或点击「+」添加图片（支持 PNG / JPG / WebP / BMP / TIFF）
- 缩略图列表，可拖拽调整顺序，右键菜单管理
- 垂直拼接 / 水平拼接
- 三种对齐方式：统一宽度（高度）/ 统一缩放比例 / 原尺寸
- 实时预览拼接效果
- 导出为 PNG / JPEG / WebP

## 开发运行

```bash
pip install -r requirements.txt
python main.py
```

## 打包

### Windows

```bash
pip install pyinstaller
pyinstaller build.spec
```

生成 `dist/迷你海报拼接器.exe`。

### macOS

在你 Mac 上运行：

```bash
# 1. 将 poster_stitcher 文件夹拷贝到 Mac
# 2. 安装依赖
pip3 install -r requirements.txt
pip3 install pyinstaller

# 3. 打包为 .app
pyinstaller build_mac.spec

# 4. 生成的 .app 在 dist/迷你海报拼接器.app
```

如果提示「已损坏，无法打开」，执行：
```bash
xattr -cr dist/迷你海报拼接器.app
```

## 技术栈

- Python 3.10+
- PySide6 (GUI)
- Pillow (图像处理)
- PyInstaller (打包)
