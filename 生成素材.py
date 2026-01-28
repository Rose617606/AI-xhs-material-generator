# -*- coding: utf-8 -*-
"""
小红书素材自动生成脚本
功能：
1. DeepSeek AI 根据选题生成文稿
2. 即梦API生成配图
3. Playwright渲染HTML为PNG
"""

import json
import os
import sys
import base64
import requests
import re
from pathlib import Path

# 修复 Windows 控制台中文乱码（尽力而为）
try:
    sys.stdout.reconfigure(encoding="utf-8")
    sys.stderr.reconfigure(encoding="utf-8")
except Exception:
    pass

# ============ 路径配置 ============
SCRIPT_DIR = Path(__file__).parent
CONFIG_PATH = SCRIPT_DIR / "config.json"
ENV_PATH = SCRIPT_DIR / ".env"
PROMPT_TEMPLATE_PATH = SCRIPT_DIR / "提示词模板.json"
CONTENT_PROMPT_PATH = SCRIPT_DIR / "文稿提示词.json"
COVER_TEMPLATE_PATH = SCRIPT_DIR / "封面模板.html"
CONTENT_TEMPLATE_PATH = SCRIPT_DIR / "内容页模板.html"
COVERS_DIR = SCRIPT_DIR / "covers"
OUTPUT_DIR = SCRIPT_DIR / "output"

# 确保输出目录存在
OUTPUT_DIR.mkdir(exist_ok=True)
COVERS_DIR.mkdir(exist_ok=True)


def load_env():
    """
    从.env文件加载环境变量
    """
    if not ENV_PATH.exists():
        print(f"[警告] 未找到.env文件，请创建并配置API Key")
        return
    
    with open(ENV_PATH, "r", encoding="utf-8") as f:
        for line in f:
            line = line.strip()
            if line and not line.startswith("#") and "=" in line:
                key, value = line.split("=", 1)
                os.environ[key.strip()] = value.strip()


# 加载环境变量
load_env()


def load_json(path):
    """加载JSON文件"""
    with open(path, "r", encoding="utf-8") as f:
        return json.load(f)


def save_json(path, data):
    """保存JSON文件"""
    with open(path, "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=2)


# ============ DeepSeek API调用 ============
class DeepSeekAPI:
    """
    DeepSeek AI 文稿生成API封装
    文档: https://api-docs.deepseek.com/
    """
    
    def __init__(self, api_key, base_url="https://api.deepseek.com"):
        self.api_key = api_key
        self.base_url = base_url.rstrip("/")
    
    def generate_content(self, topic, prompt_template):
        """
        根据选题生成小红书文稿
        @param topic: 选题
        @param prompt_template: 提示词模板对象
        @return: 生成的内容字典 或 None
        """
        system_prompt = prompt_template.get("系统提示词", "")
        user_prompt = prompt_template.get("用户提示词模板", "").replace("{选题}", topic)
        model_params = prompt_template.get("模型参数", {})
        
        headers = {
            "Authorization": f"Bearer {self.api_key}",
            "Content-Type": "application/json"
        }
        
        body = {
            "model": model_params.get("model", "deepseek-chat"),
            "messages": [
                {"role": "system", "content": system_prompt},
                {"role": "user", "content": user_prompt}
            ],
            "temperature": model_params.get("temperature", 0.7),
            "max_tokens": model_params.get("max_tokens", 2000)
        }
        
        url = f"{self.base_url}/v1/chat/completions"
        
        print(f"[DeepSeek] 正在根据选题生成文稿...")
        print(f"[选题] {topic}")
        
        try:
            resp = requests.post(url, headers=headers, json=body, timeout=60)
            result = resp.json()
            
            if "choices" in result and len(result["choices"]) > 0:
                content = result["choices"][0]["message"]["content"]
                print("[DeepSeek] 文稿生成成功!")
                
                # 解析JSON内容
                json_match = re.search(r'```json\s*([\s\S]*?)\s*```', content)
                if json_match:
                    json_str = json_match.group(1)
                else:
                    # 尝试直接解析
                    json_str = content
                
                try:
                    return json.loads(json_str)
                except json.JSONDecodeError as e:
                    print(f"[DeepSeek] JSON解析失败: {e}")
                    print(f"[原始内容] {content}")
                    return None
            else:
                print(f"[DeepSeek] 生成失败: {result.get('error', {}).get('message', '未知错误')}")
                return None
        except Exception as e:
            print(f"[DeepSeek] 请求异常: {e}")
            return None


def generate_content_from_topic(topic):
    """
    根据选题生成完整的任务数据
    @param topic: 选题
    @return: 任务数据字典
    """
    config = load_json(CONFIG_PATH)
    
    # 从环境变量读取API Key
    api_key = os.environ.get("DEEPSEEK_API_KEY", "")
    if not api_key or api_key == "你的DeepSeek_API_Key":
        print("[错误] 请先在.env文件中配置DEEPSEEK_API_KEY!")
        return None
    
    prompt_template = load_json(CONTENT_PROMPT_PATH)
    api = DeepSeekAPI(
        api_key,
        config.get("deepseek_base_url", "https://api.deepseek.com")
    )
    
    content = api.generate_content(topic, prompt_template)
    if not content:
        return None
    
    # 补充导航路径
    for i, page in enumerate(content.get("内容页", []), 1):
        if "导航路径" not in page:
            page["导航路径"] = f"Notion / Content / 0{i}"
    
    # 添加默认配图变量（可后续手动调整）
    content.setdefault("人物轮廓", "戴着头戴式耳机的小伙子")
    content.setdefault("人物动作", "盘腿坐在地上思考")
    content.setdefault("关键词物件1", "一台笔记本电脑")
    content.setdefault("关键词物件2", "一杯咖啡")
    content.setdefault("关键词物件3可选", "")
    content.setdefault("强调色名称", "克莱因蓝")
    content.setdefault("强调色HEX", "#002FA7")
    
    return content


# ============ 即梦API调用（方舟API） ============
class JimengAPI:
    """
    火山引擎方舟API - 即梦AI图片生成
    使用单个API Key认证，无需双Key签名
    """
    
    def __init__(self, api_key, model):
        self.api_key = api_key
        self.model = model
        self.base_url = "https://ark.cn-beijing.volces.com/api/v3"
    
    def generate_image(self, prompt, negative_prompt="", width=1242, height=1660):
        """
        调用即梦图片生成接口
        @param prompt: 正向提示词
        @param negative_prompt: 负向提示词
        @param width: 图片宽度
        @param height: 图片高度
        @return: 图片二进制数据 或 None
        """
        url = f"{self.base_url}/images/generations"
        
        headers = {
            "Authorization": f"Bearer {self.api_key}",
            "Content-Type": "application/json"
        }
        
        # 方舟API即梦生图请求体
        body = {
            # 注意：方舟 OpenAI 兼容接口里，model 往往是你创建的推理端点ID（例如 ep-xxxx）
            "model": self.model,
            "prompt": prompt,
            "negative_prompt": negative_prompt,
            "size": f"{width}x{height}",
            "n": 1,
            "response_format": "b64_json"
        }
        
        print(f"[即梦API] 正在生成图片...")
        print(f"[提示词] {prompt[:100]}...")
        
        try:
            resp = requests.post(url, headers=headers, json=body, timeout=120)
            result = resp.json()
            
            if "data" in result and len(result["data"]) > 0:
                # 成功，解码base64图片
                img_b64 = result["data"][0].get("b64_json")
                if img_b64:
                    print("[即梦API] 图片生成成功!")
                    return base64.b64decode(img_b64)
                # 也可能返回url
                img_url = result["data"][0].get("url")
                if img_url:
                    print("[即梦API] 图片生成成功，下载中...")
                    img_resp = requests.get(img_url, timeout=60)
                    return img_resp.content
            
            # 处理错误
            error_msg = result.get("error", {}).get("message", str(result))
            print(f"[即梦API] 生成失败: {error_msg}")
            return None
        except Exception as e:
            print(f"[即梦API] 请求异常: {e}")
            return None


def build_prompt(template, variables):
    """
    根据模板和变量构建提示词
    @param template: 提示词模板JSON对象
    @param variables: 用户填写的变量字典
    @return: (正向提示词, 负向提示词)
    """
    main_prompt = template["封面_无字底图"]["主提示词模板"]
    negative_prompt = template["封面_无字底图"]["负面提示词模板"]
    
    # 替换变量
    for key, value in variables.items():
        placeholder = "{" + key + "}"
        main_prompt = main_prompt.replace(placeholder, str(value))
        negative_prompt = negative_prompt.replace(placeholder, str(value))
    
    # 处理可选变量（如果为空则删除占位符）
    import re
    main_prompt = re.sub(r'\{[^}]+\}', '', main_prompt)
    
    return main_prompt, negative_prompt


# ============ Playwright渲染 ============
def render_html_to_png(html_path, output_path, variables=None, cover_image_path=None):
    """
    使用Playwright将HTML渲染为PNG
    @param html_path: HTML模板路径
    @param output_path: 输出PNG路径
    @param variables: 要注入的变量字典
    @param cover_image_path: 封面配图路径（仅封面使用）
    """
    try:
        from playwright.sync_api import sync_playwright
    except ImportError:
        print("[错误] 请先安装playwright: pip install playwright && playwright install chromium")
        return False
    
    print(f"[渲染] {html_path.name} -> {output_path.name}")
    
    with sync_playwright() as p:
        browser = p.chromium.launch()
        page = browser.new_page(viewport={"width": 1242, "height": 1660})
        
        # 加载HTML
        page.goto(f"file:///{html_path.as_posix()}")
        
        # 注入变量
        if variables:
            js_code = """
            (vars) => {
                // 封面模板变量
                if (vars.mainTitle && document.getElementById('mainTitle')) {
                    document.getElementById('mainTitle').innerText = vars.mainTitle;
                }
                if (vars.subTitle && document.getElementById('subTitle')) {
                    document.getElementById('subTitle').innerText = vars.subTitle;
                }
                
                // 内容页模板变量
                if (vars.pageTitle && document.getElementById('pageTitle')) {
                    document.getElementById('pageTitle').innerText = vars.pageTitle;
                }
                if (vars.navPath && document.getElementById('navPath')) {
                    document.getElementById('navPath').innerText = vars.navPath;
                }
                
                // 模块1
                if (vars.mod1Title && document.getElementById('mod1Title')) {
                    document.getElementById('mod1Title').innerText = vars.mod1Title;
                }
                if (vars.mod1Item1 && document.getElementById('mod1Item1')) {
                    document.getElementById('mod1Item1').innerText = vars.mod1Item1;
                }
                if (vars.mod1Item2 && document.getElementById('mod1Item2')) {
                    document.getElementById('mod1Item2').innerText = vars.mod1Item2;
                }
                if (vars.mod1Item3 && document.getElementById('mod1Item3')) {
                    document.getElementById('mod1Item3').innerText = vars.mod1Item3;
                }
                
                // 模块2
                if (vars.mod2Title && document.getElementById('mod2Title')) {
                    document.getElementById('mod2Title').innerText = vars.mod2Title;
                }
                if (vars.mod2Item1 && document.getElementById('mod2Item1')) {
                    document.getElementById('mod2Item1').innerText = vars.mod2Item1;
                }
                if (vars.mod2Item2 && document.getElementById('mod2Item2')) {
                    document.getElementById('mod2Item2').innerText = vars.mod2Item2;
                }
                if (vars.mod2Item3 && document.getElementById('mod2Item3')) {
                    document.getElementById('mod2Item3').innerText = vars.mod2Item3;
                }
            }
            """
            page.evaluate(js_code, variables)
        
        # 如果提供了配图路径，更新背景图
        if cover_image_path:
            js_update_bg = f"""
            () => {{
                const el = document.querySelector('.illustration');
                if (el) {{
                    el.style.backgroundImage = "url('file:///{cover_image_path.as_posix()}')";
                }}
            }}
            """
            page.evaluate(js_update_bg)
        
        # 等待渲染完成
        page.wait_for_timeout(500)
        
        # 截图
        page.screenshot(path=str(output_path), type="png")
        browser.close()
        
        print(f"[渲染] 完成: {output_path}")
        return True


# ============ 主流程 ============
def generate_materials(task_data):
    """
    主生成流程
    @param task_data: 任务数据字典，包含所有变量
    """
    print("=" * 50)
    print("小红书素材生成器")
    print("=" * 50)

    # 清理旧的内容页输出，避免本次内容页数量减少时留下残留图片造成误解
    try:
        for old_png in OUTPUT_DIR.glob("内容页*.png"):
            old_png.unlink()
    except Exception:
        # 清理失败不影响主流程（例如文件被占用）
        pass
    
    # 1. 加载配置
    config = load_json(CONFIG_PATH)
    prompt_template = load_json(PROMPT_TEMPLATE_PATH)
    jimeng_model = config.get("jimeng_model", "").strip()
    
    # 从环境变量读取方舟API Key
    ark_api_key = os.environ.get("ARK_API_KEY", "")
    
    # 检查API配置
    if not ark_api_key or ark_api_key == "你的方舟API_Key":
        print("[警告] 请先在.env文件中配置ARK_API_KEY!")
        print("[跳过] 即梦API生图步骤，将使用现有配图")
        generated_image = False
    elif not jimeng_model or jimeng_model == "jimeng-2.1-pro":
        print("[警告] 未配置可用的方舟生图model/endpoint。")
        print("[提示] 请在config.json里把 jimeng_model 改成你在方舟控制台创建的推理端点ID（通常形如 ep-xxxx）。")
        print("[跳过] 即梦API生图步骤，将使用现有配图")
        generated_image = False
    else:
        # 2. 构建提示词并调用即梦API
        prompt_vars = {
            "强调色名称": task_data.get("强调色名称", "克莱因蓝"),
            "强调色HEX": task_data.get("强调色HEX", "#002FA7"),
            "人物轮廓": task_data.get("人物轮廓", "戴耳机的小伙子"),
            "人物动作": task_data.get("人物动作", "盘腿坐着"),
            "关键词物件1": task_data.get("关键词物件1", "一只白猫"),
            "关键词物件2": task_data.get("关键词物件2", "一本书"),
            "关键词物件3可选": task_data.get("关键词物件3可选", "")
        }
        
        main_prompt, negative_prompt = build_prompt(prompt_template, prompt_vars)
        
        api = JimengAPI(ark_api_key, jimeng_model)
        img_data = api.generate_image(main_prompt, negative_prompt)
        
        if img_data:
            cover_path = COVERS_DIR / "Generated_image.png"
            with open(cover_path, "wb") as f:
                f.write(img_data)
            print(f"[保存] 配图已保存: {cover_path}")
            generated_image = True
        else:
            print("[警告] 配图生成失败，将使用现有配图")
            generated_image = False
    
    # 3. 渲染封面
    cover_vars = {
        "mainTitle": task_data.get("封面主标题", "这里是主标题"),
        "subTitle": task_data.get("封面副标题", "这里是副标题")
    }
    cover_output = OUTPUT_DIR / "封面.png"
    cover_image = COVERS_DIR / "Generated_image.png"
    
    render_html_to_png(
        COVER_TEMPLATE_PATH, 
        cover_output, 
        cover_vars,
        cover_image if cover_image.exists() else None
    )
    
    # 4. 渲染内容页
    content_pages = task_data.get("内容页", [])
    if not content_pages:
        print("[提示] 当前任务数据未包含内容页，跳过内容页渲染。")
    for i, page_data in enumerate(content_pages, 1):
        content_vars = {
            "pageTitle": page_data.get("页面标题", f"第{i}页标题"),
            "navPath": page_data.get("导航路径", f"Notion / Content / 0{i}"),
            "mod1Title": page_data.get("模块1标题", "模块一"),
            "mod1Item1": page_data.get("模块1内容1", "内容要点1"),
            "mod1Item2": page_data.get("模块1内容2", "内容要点2"),
            "mod1Item3": page_data.get("模块1内容3", "内容要点3"),
            "mod2Title": page_data.get("模块2标题", "模块二"),
            "mod2Item1": page_data.get("模块2内容1", "内容要点1"),
            "mod2Item2": page_data.get("模块2内容2", "内容要点2"),
            "mod2Item3": page_data.get("模块2内容3", "内容要点3")
        }
        content_output = OUTPUT_DIR / f"内容页{i}.png"
        render_html_to_png(CONTENT_TEMPLATE_PATH, content_output, content_vars)
    
    # 5. 完成
    print("=" * 50)
    print("生成完成! 输出文件:")
    for f in OUTPUT_DIR.glob("*.png"):
        print(f"  - {f}")
    print("=" * 50)


def generate_cover_only(task_data):
    """
    仅生成封面配图（不渲染）
    @param task_data: 任务数据字典
    """
    print("=" * 50)
    print("小红书素材生成器 - 仅生成封面配图")
    print("=" * 50)
    
    config = load_json(CONFIG_PATH)
    prompt_template = load_json(PROMPT_TEMPLATE_PATH)
    jimeng_model = config.get("jimeng_model", "").strip()
    ark_api_key = os.environ.get("ARK_API_KEY", "")
    
    if not ark_api_key or ark_api_key == "你的方舟API_Key":
        print("[错误] 请先在.env文件中配置ARK_API_KEY!")
        sys.exit(1)
    
    if not jimeng_model or jimeng_model == "ep-你的方舟生图端点ID":
        print("[错误] 请先在config.json里配置jimeng_model!")
        sys.exit(1)
    
    # 构建提示词
    prompt_vars = {
        "强调色名称": task_data.get("强调色名称", "克莱因蓝"),
        "强调色HEX": task_data.get("强调色HEX", "#002FA7"),
        "人物轮廓": task_data.get("人物轮廓", "戴耳机的小伙子"),
        "人物动作": task_data.get("人物动作", "盘腿坐着"),
        "关键词物件1": task_data.get("关键词物件1", "一只白猫"),
        "关键词物件2": task_data.get("关键词物件2", "一本书"),
        "关键词物件3可选": task_data.get("关键词物件3可选", "")
    }
    
    main_prompt, negative_prompt = build_prompt(prompt_template, prompt_vars)
    
    # 如果勾选了"不要水印"，在负面提示词中加强
    if task_data.get("不要水印", True):
        negative_prompt += "，水印，签名，logo，文字，标记"
    
    api = JimengAPI(ark_api_key, jimeng_model)
    img_data = api.generate_image(main_prompt, negative_prompt)
    
    if img_data:
        cover_path = COVERS_DIR / "Generated_image.png"
        with open(cover_path, "wb") as f:
            f.write(img_data)
        print(f"[保存] 配图已保存: {cover_path}")
    else:
        print("[错误] 配图生成失败!")
        sys.exit(1)
    
    print("=" * 50)
    print("[完成] 封面配图生成成功")
    print("=" * 50)


def render_only(task_data):
    """
    仅渲染 HTML -> PNG（不调用API）
    @param task_data: 任务数据字典
    """
    print("=" * 50)
    print("小红书素材生成器 - 仅渲染PNG")
    print("=" * 50)
    
    # 清理旧的内容页输出
    try:
        for old_png in OUTPUT_DIR.glob("内容页*.png"):
            old_png.unlink()
    except Exception:
        pass
    
    # 渲染封面
    cover_vars = {
        "mainTitle": task_data.get("封面主标题", "这里是主标题"),
        "subTitle": task_data.get("封面副标题", "这里是副标题")
    }
    cover_output = OUTPUT_DIR / "封面.png"
    cover_image = COVERS_DIR / "Generated_image.png"
    
    render_html_to_png(
        COVER_TEMPLATE_PATH, 
        cover_output, 
        cover_vars,
        cover_image if cover_image.exists() else None
    )
    
    # 渲染内容页
    content_pages = task_data.get("内容页", [])
    if not content_pages:
        print("[提示] 当前任务数据未包含内容页，跳过内容页渲染。")
    for i, page_data in enumerate(content_pages, 1):
        content_vars = {
            "pageTitle": page_data.get("页面标题", f"第{i}页标题"),
            "navPath": page_data.get("导航路径", f"Notion / Content / 0{i}"),
            "mod1Title": page_data.get("模块1标题", "模块一"),
            "mod1Item1": page_data.get("模块1内容1", "内容要点1"),
            "mod1Item2": page_data.get("模块1内容2", "内容要点2"),
            "mod1Item3": page_data.get("模块1内容3", "内容要点3"),
            "mod2Title": page_data.get("模块2标题", "模块二"),
            "mod2Item1": page_data.get("模块2内容1", "内容要点1"),
            "mod2Item2": page_data.get("模块2内容2", "内容要点2"),
            "mod2Item3": page_data.get("模块2内容3", "内容要点3")
        }
        content_output = OUTPUT_DIR / f"内容页{i}.png"
        render_html_to_png(CONTENT_TEMPLATE_PATH, content_output, content_vars)
    
    print("=" * 50)
    print("渲染完成! 输出文件:")
    for f in OUTPUT_DIR.glob("*.png"):
        print(f"  - {f}")
    print("=" * 50)


def main():
    """命令行入口"""
    import argparse
    parser = argparse.ArgumentParser(description="小红书素材生成器")
    parser.add_argument("--input", "-i", default="当前任务.json", help="任务数据JSON文件路径")
    parser.add_argument("--topic", "-t", help="选题（使用DeepSeek自动生成文稿）")
    parser.add_argument("--generate-only", "-g", action="store_true", help="仅生成文稿，不生成配图和渲染")
    parser.add_argument("--cover-only", action="store_true", help="仅生成封面配图")
    parser.add_argument("--render-only", action="store_true", help="仅渲染HTML为PNG")
    args = parser.parse_args()
    
    # 加载任务数据
    task_path = SCRIPT_DIR / args.input
    
    # 仅生成封面配图模式
    if args.cover_only:
        if not task_path.exists():
            print(f"[错误] 未找到任务文件: {args.input}")
            sys.exit(1)
        task_data = load_json(task_path)
        generate_cover_only(task_data)
        return
    
    # 仅渲染模式
    if args.render_only:
        if not task_path.exists():
            print(f"[错误] 未找到任务文件: {args.input}")
            sys.exit(1)
        task_data = load_json(task_path)
        render_only(task_data)
        return
    
    # 如果提供了选题，使用DeepSeek生成文稿
    if args.topic:
        print("=" * 50)
        print("小红书素材生成器 - AI写稿模式")
        print("=" * 50)
        
        task_data = generate_content_from_topic(args.topic)
        if not task_data:
            print("[错误] 文稿生成失败!")
            sys.exit(1)
        
        # 保存生成的任务数据
        output_path = SCRIPT_DIR / "当前任务.json"
        save_json(output_path, task_data)
        print(f"[保存] 文稿已保存: {output_path}")
        
        # 打印生成的内容预览
        print("\n" + "=" * 50)
        print("生成的文稿预览:")
        print("=" * 50)
        print(f"封面主标题: {task_data.get('封面主标题', '')}")
        print(f"封面副标题: {task_data.get('封面副标题', '')}")
        for i, page in enumerate(task_data.get("内容页", []), 1):
            print(f"\n--- 内容页{i}: {page.get('页面标题', '')} ---")
            print(f"  模块1: {page.get('模块1标题', '')}")
            print(f"    - {page.get('模块1内容1', '')}")
            print(f"    - {page.get('模块1内容2', '')}")
            print(f"    - {page.get('模块1内容3', '')}")
            print(f"  模块2: {page.get('模块2标题', '')}")
            print(f"    - {page.get('模块2内容1', '')}")
            print(f"    - {page.get('模块2内容2', '')}")
            print(f"    - {page.get('模块2内容3', '')}")
        print("=" * 50)
        
        if args.generate_only:
            print("\n[完成] 仅生成文稿模式，跳过配图和渲染")
            return
        
        # 继续完整流程
        generate_materials(task_data)
    else:
        # 使用现有任务文件
        if not task_path.exists():
            print(f"[提示] 未找到 {args.input}，使用变量填写示例.json")
            task_path = SCRIPT_DIR / "变量填写示例.json"
            
            if not task_path.exists():
                print("[错误] 请先创建任务数据文件!")
                sys.exit(1)
        
        task_data = load_json(task_path)
        generate_materials(task_data)


if __name__ == "__main__":
    main()
