# -*- coding: utf-8 -*-
"""
本地服务器 - 串联前端与生成脚本
启动后访问 http://localhost:5000 即可使用
"""

import json
import os
import sys
import subprocess
from pathlib import Path
from flask import Flask, request, jsonify, send_from_directory
from flask_cors import CORS

# 修复 Windows 控制台中文乱码
try:
    sys.stdout.reconfigure(encoding="utf-8")
    sys.stderr.reconfigure(encoding="utf-8")
except Exception:
    pass

# 路径配置
SCRIPT_DIR = Path(__file__).parent
OUTPUT_DIR = SCRIPT_DIR / "output"
TASK_FILE = SCRIPT_DIR / "当前任务.json"

app = Flask(__name__, static_folder=str(SCRIPT_DIR))
CORS(app)  # 允许跨域


@app.route('/')
def index():
    """
    返回前端页面
    """
    return send_from_directory(str(SCRIPT_DIR), '填写变量.html')


@app.route('/api/generate-content', methods=['POST'])
def generate_content():
    """
    只生成文稿（DeepSeek），不生成配图和渲染
    """
    try:
        data = request.get_json()
        topic = data.get('topic', '').strip()
        
        if not topic:
            return jsonify({'success': False, 'error': '请输入选题'})
        
        # 调用生成脚本（仅生成文稿模式）
        result = subprocess.run(
            [sys.executable, str(SCRIPT_DIR / '生成素材.py'), '--topic', topic, '--generate-only'],
            capture_output=True,
            text=True,
            encoding='utf-8',
            errors='ignore',
            cwd=str(SCRIPT_DIR)
        )
        
        # 读取生成的任务数据
        task_data = None
        if TASK_FILE.exists():
            with open(TASK_FILE, 'r', encoding='utf-8') as f:
                task_data = json.load(f)
        
        return jsonify({
            'success': result.returncode == 0,
            'output': result.stdout,
            'error': result.stderr if result.returncode != 0 else None,
            'task_data': task_data
        })
        
    except Exception as e:
        return jsonify({'success': False, 'error': str(e)})


@app.route('/api/generate-cover', methods=['POST'])
def generate_cover():
    """
    只生成封面配图（即梦API）
    """
    try:
        cover_data = request.get_json()
        
        # 读取现有任务数据或创建新的
        task_data = {}
        if TASK_FILE.exists():
            with open(TASK_FILE, 'r', encoding='utf-8') as f:
                task_data = json.load(f)
        
        # 更新配图变量
        task_data.update({
            "人物轮廓": cover_data.get("人物轮廓", ""),
            "人物动作": cover_data.get("人物动作", ""),
            "关键词物件1": cover_data.get("关键词物件1", ""),
            "关键词物件2": cover_data.get("关键词物件2", ""),
            "关键词物件3可选": cover_data.get("关键词物件3可选", ""),
            "强调色名称": cover_data.get("强调色名称", "克莱因蓝"),
            "强调色HEX": cover_data.get("强调色HEX", "#002FA7"),
            "不要水印": cover_data.get("不要水印", True)
        })
        
        # 保存任务数据
        with open(TASK_FILE, 'w', encoding='utf-8') as f:
            json.dump(task_data, f, ensure_ascii=False, indent=2)
        
        # 调用生成脚本（仅生成配图模式）
        result = subprocess.run(
            [sys.executable, str(SCRIPT_DIR / '生成素材.py'), '--cover-only'],
            capture_output=True,
            text=True,
            encoding='utf-8',
            errors='ignore',
            cwd=str(SCRIPT_DIR)
        )
        
        return jsonify({
            'success': result.returncode == 0,
            'output': result.stdout,
            'error': result.stderr if result.returncode != 0 else None
        })
        
    except Exception as e:
        return jsonify({'success': False, 'error': str(e)})


@app.route('/api/render', methods=['POST'])
def render_materials():
    """
    只渲染 HTML → PNG（不调用API）
    """
    try:
        task_data = request.get_json()
        
        # 保存任务数据
        with open(TASK_FILE, 'w', encoding='utf-8') as f:
            json.dump(task_data, f, ensure_ascii=False, indent=2)
        
        # 调用生成脚本（仅渲染模式）
        result = subprocess.run(
            [sys.executable, str(SCRIPT_DIR / '生成素材.py'), '--render-only'],
            capture_output=True,
            text=True,
            encoding='utf-8',
            errors='ignore',
            cwd=str(SCRIPT_DIR)
        )
        
        # 获取输出文件列表
        output_files = [f.name for f in OUTPUT_DIR.glob('*.png')]
        
        return jsonify({
            'success': result.returncode == 0,
            'output': result.stdout,
            'error': result.stderr if result.returncode != 0 else None,
            'output_files': output_files
        })
        
    except Exception as e:
        return jsonify({'success': False, 'error': str(e)})


@app.route('/api/generate-from-task', methods=['POST'])
def generate_from_task():
    """
    直接模式：使用前端提交的任务数据生成
    """
    try:
        task_data = request.get_json()
        
        if not task_data:
            return jsonify({'success': False, 'error': '任务数据为空'})
        
        # 保存任务数据
        with open(TASK_FILE, 'w', encoding='utf-8') as f:
            json.dump(task_data, f, ensure_ascii=False, indent=2)
        
        # 调用生成脚本
        result = subprocess.run(
            [sys.executable, str(SCRIPT_DIR / '生成素材.py'), '--input', '当前任务.json'],
            capture_output=True,
            text=True,
            encoding='utf-8',
            cwd=str(SCRIPT_DIR)
        )
        
        # 获取输出文件列表
        output_files = [f.name for f in OUTPUT_DIR.glob('*.png')]
        
        return jsonify({
            'success': result.returncode == 0,
            'output': result.stdout,
            'error': result.stderr if result.returncode != 0 else None,
            'output_files': output_files
        })
        
    except Exception as e:
        return jsonify({'success': False, 'error': str(e)})


@app.route('/api/open-output', methods=['POST'])
def open_output():
    """
    打开输出目录
    """
    try:
        if sys.platform == 'win32':
            os.startfile(str(OUTPUT_DIR))
        elif sys.platform == 'darwin':
            subprocess.run(['open', str(OUTPUT_DIR)])
        else:
            subprocess.run(['xdg-open', str(OUTPUT_DIR)])
        return jsonify({'success': True})
    except Exception as e:
        return jsonify({'success': False, 'error': str(e)})


@app.route('/output/<path:filename>')
def serve_output(filename):
    """
    提供输出文件访问
    """
    return send_from_directory(str(OUTPUT_DIR), filename)


@app.route('/<path:filename>')
def serve_static(filename):
    """
    提供静态文件访问（排除 API 路径）
    """
    # 排除 api 路径，避免拦截 API 请求
    if filename.startswith('api/'):
        return jsonify({'error': 'Not Found'}), 404
    return send_from_directory(str(SCRIPT_DIR), filename)


if __name__ == '__main__':
    print("=" * 50)
    print("小红书素材生成器 - 本地服务器")
    print("=" * 50)
    print(f"请在浏览器访问: http://localhost:5000")
    print(f"按 Ctrl+C 停止服务器")
    print("=" * 50)
    app.run(host='0.0.0.0', port=5000, debug=True)
