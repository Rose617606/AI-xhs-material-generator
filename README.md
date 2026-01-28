# 小红书图文素材自动生成器

自动生成小红书图文素材（3:4比例，1242×1660 PNG）：
- ✅ **AI写稿**：DeepSeek自动生成文稿内容
- ✅ **AI配图**：火山方舟（即梦）自动生成封面图
- ✅ **自动渲染**：HTML模板渲染为PNG图片
- ✅ **Web界面**：Flask本地服务，浏览器操作，无需命令行

## 快速开始

### 1. 克隆项目

```bash
git clone <你的仓库地址>
cd <项目目录>
```

### 2. 安装依赖

**Windows PowerShell:**

```powershell
# 创建虚拟环境
python -m venv venv

# 激活虚拟环境
.\venv\Scripts\activate

# 安装Python依赖
pip install -r requirements.txt

# 安装Playwright浏览器
python -m playwright install chromium
```

**macOS/Linux:**

```bash
# 创建虚拟环境
python3 -m venv venv

# 激活虚拟环境
source venv/bin/activate

# 安装Python依赖
pip install -r requirements.txt

# 安装Playwright浏览器
python -m playwright install chromium
```

### 3. 配置API密钥

在项目根目录创建 `.env` 文件：

```ini
# 火山引擎方舟API（即梦AI生图）
ARK_API_KEY=你的方舟API_Key

# DeepSeek（AI写稿）
DEEPSEEK_API_KEY=你的DeepSeek_API_Key
```

**API密钥获取：**
- **DeepSeek**：https://platform.deepseek.com/api_keys
- **火山方舟**：https://console.volcengine.com/ark

### 4. 配置即梦端点ID

将 `config.example.json` 复制为 `config.json`，然后编辑 `config.json`，填入你的即梦推理端点ID：

```json
{
  "jimeng_model": "ep-xxxxxxxxxxxx",
  "模型名称": "Doubao-Seedream-4.0"
}
```

在火山方舟控制台 → 推理接入 → 在线推理 中查看你的端点ID（格式如 `ep-m-**********-x92rn`）。

### 5. 启动服务器

**方式1（推荐）：双击运行**

```
双击 启动服务器.bat  （Windows）
```

**方式2：命令行启动**

```powershell
# Windows
.\venv\Scripts\activate
python 服务器.py

# macOS/Linux
source venv/bin/activate
python 服务器.py
```

启动后访问：**http://localhost:5000**

## 使用说明

### Web界面操作（推荐）

1. **生成文稿**
   - 在"AI智能写稿"区域输入选题
   - 点击"AI生成文稿"按钮
   - 等待DeepSeek生成内容

2. **生成封面**
   - 填写"封面配图"区域的变量（人物轮廓、动作、物件等）
   - 勾选"不要带水印"选项
   - 点击"生成封面配图"按钮

3. **渲染素材**
   - 点击"渲染素材"按钮
   - 等待HTML渲染为PNG图片
   - 点击"打开输出文件夹"查看结果

### 命令行操作（高级）

```powershell
# 完整流程：AI写稿 + 生图 + 渲染
python 生成素材.py --topic "你的选题"

# 仅生成文稿
python 生成素材.py --topic "你的选题" --generate-only

# 仅生成封面图
python 生成素材.py --cover-only

# 仅渲染HTML为PNG
python 生成素材.py --render-only
```

## 项目结构

```
项目目录/
├── 服务器.py              # Flask后端服务
├── 生成素材.py            # 核心生成脚本
├── 填写变量.html          # Web前端界面
├── 启动服务器.bat         # 一键启动脚本（Windows）
├── 启动说明.txt           # 启动说明文档
├── config.example.json    # 配置模板（可提交）
├── config.json            # 本地配置（不要提交）
├── .env                   # API密钥（不要提交）
├── requirements.txt       # Python依赖
├── 封面模板.html          # 封面HTML模板
├── 内容页模板.html        # 内容页HTML模板
├── 提示词模板.json        # 即梦生图提示词
├── 文稿提示词.json        # DeepSeek文稿提示词
├── 变量填写示例.json      # 变量示例
├── 当前任务.json          # 当前任务数据（运行时生成）
├── covers/                # 封面图片目录
│   └── Generated_image.png
└── output/                # 输出PNG目录
    ├── 封面.png
    ├── 内容页1.png
    └── 内容页2.png
```

## 常见问题

### Q: 提示"无法连接服务器"？
**A:** 确保Flask服务器已启动，检查终端是否显示 `Running on http://127.0.0.1:5000`

### Q: 端口被占用怎么办？
**A:** 使用 `启动服务器.bat` 会自动清理旧进程。或手动清理：
```powershell
netstat -ano | findstr :5000
taskkill /F /PID <进程ID>
```

### Q: 修改代码后不生效？
**A:** 服务器已开启debug模式，会自动热重载。如不生效，Ctrl+C重启服务器。

### Q: 没有配置API密钥会怎样？
**A:** 
- 缺少`DEEPSEEK_API_KEY`：无法使用AI写稿功能
- 缺少`ARK_API_KEY`：无法使用AI生图功能，需手动放置封面图到 `covers/` 目录

### Q: 如何获取火山方舟端点ID？
**A:** 
1. 访问 https://console.volcengine.com/ark
2. 进入"推理接入" → "在线推理"
3. 找到 Doubao-Seedream 模型
4. 复制端点ID（格式如 `ep-m-xxxxxxxxxxxx-xxxxx`）

### Q: 生成的图片在哪里？
**A:** 所有输出PNG都在 `output/` 目录，点击Web界面的"打开输出文件夹"即可查看。

### Q: 如何自定义样式和提示词？
**A:** 
- **修改颜色方案**：编辑 `提示词模板.json`
- **修改排版样式**：编辑 `封面模板.html` 和 `内容页模板.html`
- **修改AI提示词**：编辑 `文稿提示词.json`

## 注意事项

### ⚠️ 不要提交到Git的文件

请确保 `.gitignore` 包含以下内容：

```gitignore
# 敏感信息
.env

# Python虚拟环境
venv/
__pycache__/
*.pyc
*.pyo

# 运行时生成的文件
当前任务.json
covers/Generated_image.png
output/*.png

# IDE配置
.vscode/
.idea/
```

### 📋 需要提交的文件

```
✅ 所有 .py 文件
✅ 所有 .html 文件
✅ 所有 .json 配置文件（除了当前任务.json、config.json）
✅ requirements.txt
✅ README.md
✅ .gitignore
✅ 启动服务器.bat
✅ 启动说明.txt
✅ config.example.json（配置模板）
✅ covers/ 目录（但不包含 Generated_image.png）
✅ output/ 目录（但不包含 .png 文件）
```

### 🔐 配置示例文件（可选）

可以创建 `.env.example` 作为配置模板：

```ini
# 火山引擎方舟API（即梦AI生图）
ARK_API_KEY=your_ark_api_key_here

# DeepSeek（AI写稿）
DEEPSEEK_API_KEY=your_deepseek_api_key_here
```

## 技术栈

- **后端**：Flask（Python Web框架）
- **前端**：原生HTML/JavaScript
- **渲染引擎**：Playwright（HTML转PNG）
- **AI服务**：
  - DeepSeek API（文稿生成）
  - 火山方舟即梦API（图片生成）

## 开发环境

- Python 3.8+
- Chromium（Playwright自动安装）

## License

MIT License

## 贡献

欢迎提交Issue和Pull Request！

## 更新日志

### v2.0.0
- ✨ 新增Web界面，支持浏览器操作
- ✨ Flask后端服务，前后端分离
- ✨ 模块化生成流程（文稿、配图、渲染可单独执行）
- ✨ 支持"不要带水印"选项
- ✨ 自动清理旧PNG文件
- ✨ 一键启动脚本

### v1.0.0
- 🎉 初始版本
- ✅ DeepSeek AI写稿
- ✅ 火山方舟即梦生图
- ✅ HTML模板渲染为PNG
