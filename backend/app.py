import os
import time
import requests
import mimetypes
import uuid
import zipfile
import io
import json
import re
import threading
import concurrent.futures
from flask import Flask, request, jsonify, send_from_directory, send_file, Response, stream_with_context
from flask_cors import CORS
from bs4 import BeautifulSoup
from urllib.parse import urljoin, urlparse, unquote

app = Flask(__name__)
CORS(app)

BASE_DOWNLOAD_FOLDER = os.path.join(os.getcwd(), 'downloads')
if not os.path.exists(BASE_DOWNLOAD_FOLDER):
    os.makedirs(BASE_DOWNLOAD_FOLDER)

TASKS = {}

USER_AGENTS = [
    "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36",
]

# 严格的 MIME 类型映射
ACCEPTED_MIME_TYPES = {
    'application/pdf': '.pdf',
    'application/msword': '.doc',
    'application/vnd.openxmlformats-officedocument.wordprocessingml.document': '.docx',
    'application/vnd.ms-excel': '.xls',
    'application/vnd.openxmlformats-officedocument.spreadsheetml.sheet': '.xlsx',
    'application/vnd.ms-powerpoint': '.ppt',
    'application/vnd.openxmlformats-officedocument.presentationml.presentation': '.pptx',
    'application/zip': '.zip',
    'application/x-zip-compressed': '.zip',
    'application/octet-stream': '.bin', # 很多老旧系统会把 docx 当作二进制流
    'image/jpeg': '.jpg',
    'image/png': '.png',
    'image/gif': '.gif',
}

# 垃圾文件后缀黑名单 (绝对不要下载这些)
BLACKLIST_EXTS = ['.jsp', '.asp', '.aspx', '.php', '.html', '.htm', '.js', '.css']

def get_random_headers(referer_url):
    import random
    return {
        'User-Agent': random.choice(USER_AGENTS),
        'Referer': referer_url
    }

def get_filename_from_cd(cd_header):
    """
    专门解析 Content-Disposition，解决中文乱码和长文件名问题
    """
    if not cd_header:
        return None
    
    # 1. 优先尝试 filename*=UTF-8''xxx (标准格式)
    fname_star = re.findall(r"filename\*=UTF-8''([^;]+)", cd_header, flags=re.IGNORECASE)
    if fname_star:
        return unquote(fname_star[0])
    
    # 2. 尝试 filename="xxx" (可能包含 URL 编码)
    fname_quote = re.findall(r'filename="([^"]+)"', cd_header, flags=re.IGNORECASE)
    if fname_quote:
        name = fname_quote[0]
        # 尝试解码，防止出现 %E4%B8... 这种文件名
        try:
            return unquote(name)
        except:
            return name
            
    # 3. 尝试 filename=xxx (无引号)
    fname_plain = re.findall(r'filename=([^; ]+)', cd_header, flags=re.IGNORECASE)
    if fname_plain:
        return unquote(fname_plain[0])
        
    return None

def background_scrape_task(task_id, target_url, selector, name_rule):
    task = TASKS[task_id]
    task_folder = os.path.join(BASE_DOWNLOAD_FOLDER, task_id)
    os.makedirs(task_folder)

    def add_log(msg):
        task['logs'].append(msg)

    try:
        add_log(f"Connecting to {target_url}...")
        headers = get_random_headers(target_url)
        
        # 1. 解析页面
        response = requests.get(target_url, headers=headers, timeout=15)
        response.encoding = response.apparent_encoding
        soup = BeautifulSoup(response.text, 'html.parser')
        elements = soup.select(selector)
        
        urls_to_download = []
        seen = set()
        for el in elements:
            raw_url = el.get('href') or el.get('src') or el.get('data-src') or el.get('onclick')
            if raw_url:
                # 处理一些 onclick="window.open('...')" 的情况
                if "window.open" in raw_url:
                    raw_url = raw_url.split("'")[1]
                
                full_url = urljoin(target_url, raw_url)
                if full_url not in seen:
                    # 简单过滤明显不需要的
                    if full_url.startswith('javascript:') or full_url.startswith('mailto:'):
                        continue
                    seen.add(full_url)
                    urls_to_download.append(full_url)

        total = len(urls_to_download)
        task['total'] = total
        add_log(f"Found {total} links. Filtering...")
        
        if total == 0:
            task['status'] = 'completed'
            return

        # --- 强化的下载函数 ---
        def download_one(url, idx):
            try:
                # stream=True 只请求头，不下载内容
                with requests.get(url, headers=headers, stream=True, timeout=15) as r:
                    if r.status_code != 200:
                        return

                    content_type = r.headers.get('Content-Type', '').split(';')[0].lower().strip()
                    content_disp = r.headers.get('Content-Disposition', '')
                    
                    # --- 步骤 1: 确定真实后缀 ---
                    real_ext = None
                    
                    # A. 优先从 MIME 判断
                    if content_type in ACCEPTED_MIME_TYPES:
                        real_ext = ACCEPTED_MIME_TYPES[content_type]
                    # B. 其次看 URL，但要小心 .jsp
                    else:
                        path_ext = os.path.splitext(urlparse(url).path)[1].lower()
                        if path_ext and path_ext not in BLACKLIST_EXTS:
                            real_ext = path_ext

                    # 如果最终判断出来是黑名单文件（如 .jsp），且 MIME 也是 html，直接丢弃
                    if (not real_ext) or (real_ext in BLACKLIST_EXTS):
                        # 最后的挽救：如果 URL 包含 .doc 但 MIME 是 octet-stream
                        if '.doc' in url and 'application/octet-stream' in content_type:
                            real_ext = '.doc' if '.doc' in url else '.docx'
                        else:
                            return # 这是一个网页或脚本，跳过

                    # --- 步骤 2: 确定真实文件名 ---
                    server_filename = get_filename_from_cd(content_disp)
                    
                    if server_filename:
                        # 如果服务器给了名字 (如: 十佳班级.docx)，直接用
                        # 再次清洗一下，防止服务器返回的名字里还带 .jsp
                        if server_filename.endswith('.jsp'):
                            server_filename = server_filename[:-4]
                        
                        # 修正乱码 (ISO-8859-1 转 UTF-8 常见问题)
                        try:
                            server_filename = server_filename.encode('iso-8859-1').decode('utf-8')
                        except:
                            pass
                            
                        filename = server_filename
                    else:
                        # 服务器没给名字，自己造
                        original_name = unquote(os.path.basename(urlparse(url).path))
                        # 去除 .jsp 后缀
                        if original_name.endswith('.jsp'):
                            original_name = original_name[:-4]

                        # 只保留安全字符
                        safe_name = "".join([c for c in original_name if c.isalpha() or c.isdigit() or c in '._-() '])
                        if len(safe_name) < 2:
                            filename = f"{name_rule}_{idx}{real_ext}"
                        else:
                            filename = safe_name

                    # --- 步骤 3: 强制修正后缀 ---
                    # 确保文件名以正确的后缀结尾 (比如 filename 是 "report"，real_ext 是 ".docx")
                    if not filename.lower().endswith(real_ext):
                        filename += real_ext

                    # --- 下载 ---
                    save_path = os.path.join(task_folder, filename)
                    
                    with open(save_path, 'wb') as f:
                        for chunk in r.iter_content(chunk_size=8192):
                            f.write(chunk)
                    
                    task['files'].append(f"{task_id}/{filename}")
                        
            except Exception:
                pass
            finally:
                task['current'] += 1

        # 多线程执行
        with concurrent.futures.ThreadPoolExecutor(max_workers=8) as executor:
            futures = [executor.submit(download_one, url, i+1) for i, url in enumerate(urls_to_download)]
            concurrent.futures.wait(futures)

        task['status'] = 'completed'
        add_log("All downloads finished.")

    except Exception as e:
        task['status'] = 'error'
        add_log(f"Error: {str(e)}")


# --- 接口路由 (保持不变) ---
@app.route('/api/scrape/start', methods=['POST'])
def start_scrape_task():
    data = request.json
    target_url = data.get('target_url')
    selector = data.get('selector', 'img, a') # 建议前端选 Auto，传 img, a
    name_rule = data.get('name_rule', 'file')

    if not target_url: return jsonify({"error": "Target URL is required"}), 400

    task_id = str(int(time.time())) + "_" + str(uuid.uuid4())[:8]
    TASKS[task_id] = {'status': 'running', 'total': 0, 'current': 0, 'logs': [], 'files': []}

    thread = threading.Thread(target=background_scrape_task, args=(task_id, target_url, selector, name_rule))
    thread.start()

    return jsonify({"task_id": task_id, "message": "Task started"})

@app.route('/api/scrape/stream/<task_id>')
def stream_progress(task_id):
    def generate():
        last_log_index = 0
        last_file_count = 0
        while True:
            if task_id not in TASKS:
                yield f"data: {json.dumps({'error': 'Task not found'})}\n\n"
                break
            task = TASKS[task_id]
            new_logs = task['logs'][last_log_index:]
            last_log_index = len(task['logs'])
            new_files = task['files'][last_file_count:]
            last_file_count = len(task['files'])
            data = {'status': task['status'], 'total': task['total'], 'current': task['current'], 'new_logs': new_logs, 'new_files': new_files}
            yield f"data: {json.dumps(data)}\n\n"
            if task['status'] in ['completed', 'error']: break
            time.sleep(0.5)
    return Response(stream_with_context(generate()), mimetype='text/event-stream')

@app.route('/downloads/<path:filename>')
def download_file(filename):
    return send_from_directory(BASE_DOWNLOAD_FOLDER, filename)

@app.route('/api/download-zip/<task_id>', methods=['GET'])
def download_zip(task_id):
    folder_path = os.path.join(BASE_DOWNLOAD_FOLDER, task_id)
    if not os.path.exists(folder_path): return jsonify({"error": "Task not found"}), 404
    memory_file = io.BytesIO()
    with zipfile.ZipFile(memory_file, 'w', zipfile.ZIP_DEFLATED) as zf:
        for root, dirs, files in os.walk(folder_path):
            for file in files:
                zf.write(os.path.join(root, file), arcname=file)
    memory_file.seek(0)
    return send_file(memory_file, mimetype='application/zip', as_attachment=True, download_name=f'task_{task_id}.zip')

if __name__ == '__main__':
    app.run(debug=True, port=5000, threaded=True)