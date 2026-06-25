<template>
  <div class="app-container">
    <!-- 顶部导航 -->
    <header class="navbar">
      <div class="nav-brand">
        <div class="logo-box">
          <svg width="20" height="20" viewBox="0 0 24 24" fill="none" stroke="white" stroke-width="2.5"><path d="M12 2L2 7l10 5 10-5-10-5zM2 17l10 5 10-5M2 12l10 5 10-5"/></svg>
        </div>
        <div class="brand-text">
          <h1>DataScraper</h1>
        </div>
      </div>
      
      <!-- 状态指示器 -->
      <div class="status-tag" :class="{ 'is-active': loading }">
        <div class="status-dot"></div>
        <span class="status-label">{{ loading ? 'RUNNING' : 'IDLE' }}</span>
      </div>
    </header>

    <div class="main-body">
      <!-- 左侧控制台 -->
      <aside class="sidebar">
        <section class="panel-section">
          <h2 class="section-header">
            <svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" style="margin-right: 8px">
              <path d="M12.22 2h-.44a2 2 0 0 0-2 2v.18a2 2 0 0 1-1 1.73l-.43.25a2 2 0 0 1-2 0l-.15-.08a2 2 0 0 0-2.73.73l-.22.38a2 2 0 0 0 .73 2.73l.15.1a2 2 0 0 1 1 1.72v.51a2 2 0 0 1-1 1.74l-.15.09a2 2 0 0 0-.73 2.73l.22.38a2 2 0 0 0 2.73.73l.15-.08a2 2 0 0 1 2 0l.43.25a2 2 0 0 1 1 1.73V20a2 2 0 0 0 2 2h.44a2 2 0 0 0 2-2v-.18a2 2 0 0 1 1-1.73l.43-.25a2 2 0 0 1 2 0l.15.08a2 2 0 0 0 2.73-.73l.22-.38a2 2 0 0 0-.73-2.73l-.15-.1a2 2 0 0 1-1-1.72v-.51a2 2 0 0 1 1-1.74l.15-.09a2 2 0 0 0 .73-2.73l-.22-.38a2 2 0 0 0-2.73-.73l-.15.08a2 2 0 0 1-2 0l-.43-.25a2 2 0 0 1-1-1.73V4a2 2 0 0 0-2-2z"></path>
              <circle cx="12" cy="12" r="3"></circle>
            </svg>
            TASK CONFIG
          </h2>

          <div class="input-block">
            <label>Target URL</label>
            <div class="input-wrapper">
              <input v-model="targetUrl" type="text" placeholder="https://example.com" :disabled="loading" />
            </div>
          </div>

          <div class="row-group">
            <!-- 优化：下拉选择菜单 -->
            <div class="input-block">
              <label>File Type</label>
              <div class="select-wrapper">
                <select v-model="selectedType" class="custom-select" :disabled="loading">
                  <option v-for="opt in scrapeOptions" :key="opt.label" :value="opt.value">
                    {{ opt.label }}
                  </option>
                </select>
                <svg class="select-arrow" width="12" height="12" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><polyline points="6 9 12 15 18 9"></polyline></svg>
              </div>
            </div>

            <div class="input-block">
              <label>Prefix</label>
              <input v-model="nameRule" type="text" placeholder="file" :disabled="loading" class="code-font"/>
            </div>
          </div>

          <!-- 条件渲染：只有选 Custom 时才显示输入框 -->
          <div class="input-block" v-if="selectedType === 'custom'" style="margin-top: 12px;">
            <label>Custom Selector</label>
            <input v-model="customSelector" type="text" placeholder="e.g. div.content img" :disabled="loading" class="code-font"/>
          </div>

          <button class="primary-btn" @click="startScrape" :disabled="loading">
            <span v-if="!loading" class="btn-content">
              <svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.5"><polygon points="5 3 19 12 5 21 5 3"></polygon></svg>
              Start Extraction
            </span>
            <span v-else class="btn-content">
              <svg class="spinner" width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.5"><path d="M21 12a9 9 0 1 1-6.219-8.56"></path></svg>
              Processing...
            </span>
          </button>
        </section>

        <!-- 进度条：真实进度显示 -->
        <section class="panel-section" v-show="loading || progress > 0">
          <div class="progress-info">
            <span class="p-status">{{ statusText }}</span>
            <!-- 显示具体的下载数量 -->
            <span class="p-val" v-if="totalCount > 0">
              File: {{ downloadedCount }}/{{ totalCount }}
            </span>
            <span class="p-val" v-else>
              {{ Math.floor(progress) }}%
            </span>
          </div>
          <div class="progress-track-sharp">
            <div class="progress-bar-cyan" :style="{ width: progress + '%' }"></div>
          </div>
        </section>

        <!-- 终端日志 -->
        <section class="terminal-panel">
          <div class="term-head">
            <span>CONSOLE</span>
            <button class="clear-icon" @click="logs=[]" title="Clear">
              <svg width="12" height="12" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><polyline points="3 6 5 6 21 6"></polyline><path d="M19 6v14a2 2 0 0 1-2 2H7a2 2 0 0 1-2-2V6m3 0V4a2 2 0 0 1 2-2h4a2 2 0 0 1 2 2v2"></path></svg>
            </button>
          </div>
          <div class="term-content" ref="logContainer">
            <div v-for="(log, i) in logs" :key="i" class="log-item">
              <span class="log-arrow">➜</span> {{ log }}
            </div>
            <div v-if="loading" class="log-cursor">_</div>
          </div>
        </section>
      </aside>

      <!-- 右侧展示区 -->
      <main class="content-panel">
        <div class="panel-header">
          <div style="display: flex; align-items: center; gap: 12px;">
            <h2>Captured Assets</h2>
            <div class="count-tag" v-if="files.length">{{ files.length }} items</div>
          </div>
          
          <!-- 新增：ZIP 下载按钮 (仅当有文件时显示) -->
          <button v-if="files.length" @click="downloadZip" class="zip-btn">
            <svg width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><path d="M21 15v4a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2v-4"></path><polyline points="7 10 12 15 17 10"></polyline><line x1="12" y1="15" x2="12" y2="3"></line></svg>
            Download ZIP
          </button>
        </div>

        <div class="gallery-scroll">
          <div class="gallery-grid" v-if="files.length">
            <div 
              v-for="(file, index) in files" 
              :key="file" 
              class="img-card fade-in"
              :style="{ animationDelay: '0s' }" 
            >
              <div class="img-wrapper">
                <!-- 核心逻辑：如果是图片显示图片，否则显示图标 -->
                <img 
                  v-if="isImage(file)"
                  :src="`http://127.0.0.1:5000/downloads/${file}`" 
                  loading="lazy" 
                />
                
                <!-- 文档类型的图标占位符 -->
                <div v-else class="doc-placeholder">
                  <!-- PDF Icon -->
                  <svg v-if="file.toLowerCase().endsWith('.pdf')" viewBox="0 0 24 24" fill="none" stroke="#ef4444" stroke-width="1.5">
                    <path d="M14 2H6a2 2 0 0 0-2 2v16a2 2 0 0 0 2 2h12a2 2 0 0 0 2-2V8z"></path>
                    <polyline points="14 2 14 8 20 8"></polyline>
                    <path d="M9 15h6"></path><path d="M9 11h6"></path><path d="M9 19h4"></path>
                  </svg>
                  <!-- Excel Icon -->
                  <svg v-else-if="file.toLowerCase().includes('xls')" viewBox="0 0 24 24" fill="none" stroke="#10b981" stroke-width="1.5">
                    <path d="M14 2H6a2 2 0 0 0-2 2v16a2 2 0 0 0 2 2h12a2 2 0 0 0 2-2V8z"></path>
                    <polyline points="14 2 14 8 20 8"></polyline>
                    <path d="M8 13h8"></path><path d="M8 17h8"></path><path d="M10 9h4"></path>
                  </svg>
                  <!-- Word/Text Icon -->
                  <svg v-else viewBox="0 0 24 24" fill="none" stroke="#3b82f6" stroke-width="1.5">
                     <path d="M14 2H6a2 2 0 0 0-2 2v16a2 2 0 0 0 2 2h12a2 2 0 0 0 2-2V8z"></path>
                     <polyline points="14 2 14 8 20 8"></polyline>
                     <line x1="16" y1="13" x2="8" y2="13"></line>
                     <line x1="16" y1="17" x2="8" y2="17"></line>
                     <polyline points="10 9 9 9 8 9"></polyline>
                  </svg>
                </div>

                <div class="img-overlay">
                  <a :href="`http://127.0.0.1:5000/downloads/${file}`" target="_blank" class="download-pill">
                    View ↗
                  </a>
                </div>
              </div>
              
              <div class="img-meta">
                <span class="fname" :title="file.split('/').pop()">{{ file.split('/').pop() }}</span>
                <!-- 动态后缀名 Badge -->
                <span class="badge" :class="getFileTypeClass(file)">
                  {{ getFileExtension(file) }}
                </span>
              </div>
            </div>
          </div>

          <!-- 空状态 -->
          <div class="empty-state" v-else>
            <div class="empty-icon-svg">
              <svg width="48" height="48" viewBox="0 0 24 24" fill="none" stroke="#cbd5e1" stroke-width="1.5" stroke-linecap="round" stroke-linejoin="round">
                <rect x="3" y="3" width="18" height="18" rx="2" ry="2"></rect>
                <line x1="3" y1="9" x2="21" y2="9"></line>
                <line x1="9" y1="21" x2="9" y2="9"></line>
              </svg>
            </div>
            <p>Ready to extract data</p>
          </div>
        </div>
      </main>
    </div>
  </div>
</template>

<script setup>
import { ref, watch, nextTick, onUnmounted } from 'vue';
import axios from 'axios';

// --- 基础状态变量 ---
const targetUrl = ref('https://file-examples.com/index.php/sample-documents-download/sample-doc-download/'); // 示例 URL
const nameRule = ref('data');
const loading = ref(false);
const logs = ref([]);
const files = ref([]);

// --- 进度条与计数器 ---
const progress = ref(0);
const statusText = ref('Ready');
const currentTaskId = ref(null);
const downloadedCount = ref(0);
const totalCount = ref(0);
const logContainer = ref(null);

let eventSource = null; // SSE 连接对象

// --- 下拉菜单配置 ---
const selectedType = ref('auto');
const customSelector = ref('');
const scrapeOptions = [
  { label: 'Auto (Images & Links)', value: 'auto' },
  { label: 'Images Only',           value: 'img' },
  { label: 'Word Docs (.doc/docx)', value: "a[href$='.doc'], a[href$='.docx']" },
  { label: 'PDF Documents',         value: "a[href$='.pdf']" },
  { label: 'Excel (.xls/xlsx)',     value: "a[href$='.xls'], a[href$='.xlsx']" },
  { label: 'PowerPoint (.ppt)',     value: "a[href$='.ppt'], a[href$='.pptx']" },
  { label: 'Text Files (.txt)',     value: "a[href$='.txt']" },
  { label: 'Custom Selector...',    value: 'custom' }
];

// --- 辅助函数：文件类型判断 ---
const IMG_EXTS = ['.jpg', '.jpeg', '.png', '.gif', '.bmp', '.webp', '.svg'];

const isImage = (filepath) => {
  if(!filepath) return false;
  const ext = '.' + filepath.split('.').pop().toLowerCase();
  return IMG_EXTS.includes(ext);
};

const getFileExtension = (filepath) => {
  return filepath.split('.').pop().toUpperCase();
};

const getFileTypeClass = (filepath) => {
  const ext = filepath.split('.').pop().toLowerCase();
  if (['pdf'].includes(ext)) return 'badge-pdf';
  if (['xls', 'xlsx'].includes(ext)) return 'badge-xls';
  if (['doc', 'docx'].includes(ext)) return 'badge-doc';
  return '';
};

// --- 核心操作：开始采集 (SSE 实现) ---
const startScrape = async () => {
  if (!targetUrl.value) return;

  // 重置 UI 状态
  loading.value = true;
  files.value = [];
  logs.value = ['> Connecting to server...'];
  progress.value = 0;
  downloadedCount.value = 0;
  totalCount.value = 0;
  statusText.value = 'Initializing...';
  
  // 计算最终 Selector
  let finalSelector = '';
  if (selectedType.value === 'auto') finalSelector = 'img, a';
  else if (selectedType.value === 'custom') finalSelector = customSelector.value || 'img';
  else finalSelector = selectedType.value;

  try {
    // 1. 发起 POST 请求，获取 task_id
    const response = await axios.post('http://127.0.0.1:5000/api/scrape/start', {
      target_url: targetUrl.value,
      selector: finalSelector,
      name_rule: nameRule.value
    });

    const taskId = response.data.task_id;
    currentTaskId.value = taskId;
    logs.value.push(`> Task ID: ${taskId} created.`);

    // 2. 建立 SSE 长连接监听进度
    if (eventSource) eventSource.close(); // 如果有旧连接先关掉
    
    eventSource = new EventSource(`http://127.0.0.1:5000/api/scrape/stream/${taskId}`);

    eventSource.onmessage = (event) => {
      // 解析后端发来的 JSON 数据
      const data = JSON.parse(event.data);

      // A. 更新计数和进度条
      if (data.total > 0) {
        totalCount.value = data.total;
        downloadedCount.value = data.current;
        // 计算百分比
        progress.value = (data.current / data.total) * 100;
        statusText.value = 'Downloading...';
      }

      // B. 追加新日志
      if (data.new_logs && data.new_logs.length) {
        logs.value = [...logs.value, ...data.new_logs];
      }

      // C. 追加新下载的文件
      if (data.new_files && data.new_files.length) {
        files.value = [...files.value, ...data.new_files];
      }

      // D. 判断任务结束
      if (data.status === 'completed') {
        statusText.value = 'Success';
        progress.value = 100;
        logs.value.push('> Task completed successfully.');
        closeEventSource();
      } else if (data.status === 'error') {
        statusText.value = 'Error';
        logs.value.push('> Task stopped due to error.');
        closeEventSource();
      }
    };

    eventSource.onerror = (err) => {
      console.error("SSE Error:", err);
      // closeEventSource(); // 网络波动时不一定非要关闭，视需求而定
    };

  } catch (error) {
    statusText.value = 'Error';
    logs.value.push(`> Request Failed: ${error.message}`);
    loading.value = false;
  }
};

const closeEventSource = () => {
  if (eventSource) {
    eventSource.close();
    eventSource = null;
  }
  loading.value = false;
};

// --- 下载 ZIP ---
const downloadZip = () => {
  if (currentTaskId.value) {
    // 直接跳转浏览器下载链接
    window.location.href = `http://127.0.0.1:5000/api/download-zip/${currentTaskId.value}`;
  }
};

// 日志自动滚动
watch(logs, async () => {
  await nextTick();
  if (logContainer.value) logContainer.value.scrollTop = logContainer.value.scrollHeight;
}, { deep: true });

onUnmounted(() => {
  closeEventSource();
});
</script>

<style scoped>
@import url('https://fonts.googleapis.com/css2?family=Inter:wght@400;500;700&family=JetBrains+Mono:wght@400;500&display=swap');

:root {
  --accent-color: #2563eb; 
  --accent-cyan: #06b6d4;
  --bg-app: #f8fafc;
  --bg-sidebar: #ffffff;
  --text-main: #0f172a;
  --text-gray: #64748b;
  --border-color: #e2e8f0;
  --radius-sm: 4px;
  --radius-md: 6px;
}

* { box-sizing: border-box; }

.app-container {
  height: 100vh;
  display: flex;
  flex-direction: column;
  background-color: var(--bg-app);
  font-family: 'Inter', sans-serif;
  color: var(--text-main);
}

/* ---- Navbar ---- */
.navbar {
  height: 60px;
  background: #1e293b;
  display: flex;
  justify-content: space-between;
  align-items: center;
  padding: 0 24px;
  box-shadow: 0 1px 3px rgba(0,0,0,0.1);
  z-index: 10;
}
.nav-brand { display: flex; align-items: center; gap: 12px; }
.logo-box { 
  width: 32px; height: 32px; background: var(--accent-color); 
  border-radius: var(--radius-sm); 
  display: flex; align-items: center; justify-content: center; 
}
.brand-text h1 { color: #fff; font-size: 16px; margin: 0; font-weight: 700; letter-spacing: 0.5px; }

.status-tag {
  background: rgba(255,255,255,0.1); 
  padding: 4px 10px; 
  border-radius: var(--radius-sm); 
  display: flex; align-items: center; gap: 8px; border: 1px solid rgba(255,255,255,0.1);
}
.status-tag.is-active { background: rgba(6, 182, 212, 0.15); border-color: rgba(6, 182, 212, 0.5); }
.status-dot { width: 6px; height: 6px; border-radius: 50%; background: #94a3b8; }
.is-active .status-dot { background: #22eec2; box-shadow: 0 0 8px #22eec2; animation: breathe 1.5s infinite; }
.status-label { color: #94a3b8; font-size: 11px; font-weight: 700; }
.is-active .status-label { color: #22eec2; }
@keyframes breathe { 0% { opacity: 0.5; } 50% { opacity: 1; } 100% { opacity: 0.5; } }

/* ---- Layout ---- */
.main-body { flex: 1; display: flex; overflow: hidden; }

/* ---- Sidebar ---- */
.sidebar {
  width: 360px;
  background: var(--bg-sidebar);
  border-right: 1px solid var(--border-color);
  padding: 24px;
  display: flex; flex-direction: column; gap: 24px;
  overflow-y: auto;
}

.panel-section { display: flex; flex-direction: column; gap: 14px; }

.section-header {
  font-size: 11px; font-weight: 800; color: #94a3b8; margin: 0;
  display: flex; align-items: center; letter-spacing: 0.08em; text-transform: uppercase;
}

.input-block label { display: block; font-size: 12px; font-weight: 600; margin-bottom: 6px; color: var(--text-main); }
.input-wrapper, input, select { width: 100%; }

input, select {
  padding: 10px 12px;
  font-size: 13px;
  border: 1px solid var(--border-color); 
  border-radius: var(--radius-sm);
  background: #fff; color: var(--text-main);
  transition: all 0.2s;
  font-family: 'Inter', sans-serif;
}
input:focus, select:focus { outline: none; border-color: var(--accent-color); box-shadow: 0 0 0 2px rgba(37, 99, 235, 0.1); }
.code-font { font-family: 'JetBrains Mono', monospace; font-size: 12px; }

/* 自定义 Select 样式 */
.select-wrapper { position: relative; width: 100%; }
.custom-select { appearance: none; -webkit-appearance: none; cursor: pointer; padding-right: 30px; font-weight: 500; }
.select-arrow { position: absolute; right: 10px; top: 50%; transform: translateY(-50%); color: #64748b; pointer-events: none; }

.row-group { display: flex; gap: 10px; }
.row-group .input-block { flex: 1; }

.primary-btn {
  width: 100%; padding: 12px; margin-top: 4px;
  background: var(--accent-color);
  color: #000000; 
  border: none; border-radius: var(--radius-sm);
  font-size: 13px; font-weight: 600; 
  cursor: pointer; transition: all 0.2s;
  box-shadow: 0 2px 4px rgba(37, 99, 235, 0.2);
}
.primary-btn:hover:not(:disabled) { background: #1d4ed8; color: #fff; transform: translateY(-1px); }
.primary-btn:disabled { opacity: 0.7; cursor: not-allowed; background: #94a3b8; box-shadow: none; }
.btn-content { display: flex; align-items: center; justify-content: center; gap: 8px; }
.spinner { animation: spin 1s linear infinite; }
@keyframes spin { to { transform: rotate(360deg); } }

/* ---- Progress Bar ---- */
.progress-info { display: flex; justify-content: space-between; font-size: 12px; font-weight: 600; margin-bottom: 6px; color: var(--text-main); }
.progress-track-sharp { height: 6px; background: #f1f5f9; border-radius: 2px; overflow: hidden; }
.progress-bar-cyan { height: 100%; background: linear-gradient(90deg, #2563eb, #22eec2); transition: width 0.3s ease; }

/* ---- Terminal ---- */
.terminal-panel {
  flex: 1; display: flex; flex-direction: column;
  background: #0f172a; 
  border-radius: var(--radius-md); 
  overflow: hidden; 
  min-height: 200px; 
}
.term-head {
  padding: 8px 12px; background: #1e293b; color: #94a3b8; font-size: 11px; font-weight: 700;
  display: flex; justify-content: space-between; align-items: center;
}
.clear-icon { background: none; border: none; color: inherit; cursor: pointer; padding: 2px; }
.clear-icon:hover { color: #fff; }
.term-content {
  flex: 1; padding: 12px; overflow-y: auto;
  font-family: 'JetBrains Mono', monospace; font-size: 11px; line-height: 1.6; color: #e2e8f0;
}
.log-arrow { color: #22d3ee; margin-right: 6px; }
.log-cursor { animation: blink 1s step-end infinite; }
@keyframes blink { 50% { opacity: 0; } }

/* ---- Main Content Area ---- */
.content-panel { flex: 1; padding: 0; min-width: 0; display: flex; flex-direction: column;}
.panel-header {
  padding: 16px 32px; border-bottom: 1px solid var(--border-color);
  display: flex; justify-content: space-between; align-items: center;
  background: #fff;
}
.panel-header h2 { font-size: 18px; margin: 0; color: var(--text-main); font-weight: 700; }
.count-tag { 
  background: #f1f5f9; color: #64748b; 
  padding: 3px 8px; 
  border-radius: var(--radius-md);
  font-size: 12px; font-weight: 600; border: 1px solid #e2e8f0; 
}

/* ZIP Button */
.zip-btn {
  display: flex; align-items: center; gap: 6px;
  background: white; border: 1px solid #e2e8f0;
  padding: 8px 14px; border-radius: var(--radius-sm);
  font-size: 12px; font-weight: 600; color: #475569;
  cursor: pointer; transition: all 0.2s;
}
.zip-btn:hover { border-color: #cbd5e1; background: #f8fafc; color: #0f172a; transform: translateY(-1px); box-shadow: 0 2px 4px rgba(0,0,0,0.05); }

/* Gallery */
.gallery-scroll { flex: 1; overflow-y: auto; padding-right: 4px; }
.gallery-grid {
  padding: 32px;
  display: grid; grid-template-columns: repeat(auto-fill, minmax(160px, 1fr));
  gap: 20px; 
  padding-bottom: 40px;
}

.img-card {
  background: #fff; 
  border-radius: var(--radius-md);
  box-shadow: 0 1px 3px rgba(0,0,0,0.1);
  overflow: hidden; transition: all 0.3s cubic-bezier(0.25, 0.8, 0.25, 1);
  border: 1px solid transparent;
}
.img-card:hover { transform: translateY(-4px); box-shadow: 0 12px 24px rgba(0,0,0,0.1); border-color: #93c5fd; }

.img-wrapper { height: 130px; position: relative; overflow: hidden; background: #f8fafc; }
.img-wrapper img { width: 100%; height: 100%; object-fit: cover; transition: transform 0.5s; }
.img-card:hover img { transform: scale(1.1); } 

.doc-placeholder {
  width: 100%; height: 100%; display: flex; align-items: center; justify-content: center;
  background: #f8fafc;
}
.doc-placeholder svg { width: 42px; height: 42px; opacity: 0.8; }

.img-overlay {
  position: absolute; inset: 0; background: rgba(0,0,0,0.4);
  display: flex; align-items: center; justify-content: center;
  opacity: 0; transition: opacity 0.2s;
}
.img-card:hover .img-overlay { opacity: 1; }

.download-pill {
  color: white; font-size: 10px; text-decoration: none; font-weight: 600;
  border: 1px solid rgba(255,255,255,0.8); padding: 4px 10px; border-radius: 20px;
  backdrop-filter: blur(4px);
}
.download-pill:hover { background: white; color: black; }

.img-meta { padding: 10px 12px; display: flex; justify-content: space-between; align-items: center; border-top: 1px solid #f1f5f9; }
.fname { font-size: 11px; white-space: nowrap; overflow: hidden; text-overflow: ellipsis; max-width: 90px; color: var(--text-main); font-weight: 500; }
.badge { font-size: 9px; background: #f1f5f9; padding: 2px 5px; border-radius: 3px; color: #94a3b8; font-weight: 700; }

.badge-pdf { background: #fee2e2; color: #ef4444; }
.badge-xls { background: #d1fae5; color: #059669; }
.badge-doc { background: #dbeafe; color: #2563eb; }

.fade-in { animation: fadeIn 0.4s ease-out backwards; }
@keyframes fadeIn { from { opacity: 0; transform: translateY(10px); } to { opacity: 1; transform: translateY(0); } }

.empty-state {
  height: 100%; display: flex; flex-direction: column; align-items: center; justify-content: center;
  color: #94a3b8; padding-bottom: 40px;
}
.empty-icon-svg { margin-bottom: 16px; opacity: 0.5; }

::-webkit-scrollbar { width: 6px; }
::-webkit-scrollbar-track { background: transparent; }
::-webkit-scrollbar-thumb { background: #cbd5e1; border-radius: 3px; }
::-webkit-scrollbar-thumb:hover { background: #94a3b8; }
</style>