let currentWorkflowId = null;
let appConfig = {}; 

window.addEventListener('pywebviewready', function() {
    loadWorkflows();
    loadSettings();
});

// --- [新功能] 刷新工作流列表 ---
function refreshWorkflows() {
    const btn = document.getElementById('refresh-btn');
    
    // 1. 添加旋转动画类
    btn.classList.add('spin-anim');
    
    // 2. 重新加载列表
    loadWorkflows();

    // 3. 动画结束后移除类 (0.5秒后)
    setTimeout(() => {
        btn.classList.remove('spin-anim');
    }, 500);
}

// --- 读取配置并更新 UI ---
function loadSettings() {
    pywebview.api.get_settings().then(res => {
        appConfig = res;
        const host = res.local?.host || '127.0.0.1:8188';
        document.getElementById('conn-status').innerText = `🏠 本地: ${host}`;
        const input = document.getElementById('local-host');
        if (input) input.value = host;
    });
}

// --- 加载工作流列表 ---
function loadWorkflows() {
    pywebview.api.list_workflows().then(list => {
        const container = document.getElementById('workflow-list');
        container.innerHTML = ''; // 先清空旧列表

        if (list.length === 0) {
            container.innerHTML = `<div class="p-4 text-center text-red-500 text-sm">未找到工作流</div>`;
            return;
        }
        list.forEach(wf => {
            const btn = document.createElement('button');
            btn.className = 'w-full text-left px-4 py-3 rounded-lg text-sm font-medium text-gray-700 hover:bg-blue-50 hover:text-blue-700 transition flex items-center gap-2 mb-1';
            btn.innerHTML = `<span class="text-lg">📄</span> <span>${wf.name}</span>`;
            btn.onclick = () => selectWorkflow(wf);
            container.appendChild(btn);
        });
    });
}

// --- 保存配置 ---
function saveSettings() {
    const newConfig = {
        mode: 'local', 
        local: {
            host: document.getElementById('local-host').value,
            protocol: "http"
        }
    };

    pywebview.api.save_settings(newConfig).then(() => {
        toggleSettings();
        loadSettings(); 
        alert('已保存本地地址');
    });
}

function toggleSettings() {
    const modal = document.getElementById('settings-modal');
    modal.classList.toggle('hidden');
}

// --- 生成逻辑 ---
function generate() {
    if (!currentWorkflowId) return;

    const inputs = {};
    document.querySelectorAll('[id^="input-"]').forEach(dom => {
        inputs[dom.id.replace('input-', '')] = dom.value;
    });

    document.getElementById('loading').classList.remove('hidden');
    document.getElementById('gen-btn').disabled = true;
    
    document.getElementById('loading-text').innerText = '🏠 本地生成中...';

    pywebview.api.run_generation(currentWorkflowId, inputs).then(res => {
        document.getElementById('loading').classList.add('hidden');
        document.getElementById('gen-btn').disabled = false;

        if (res.status === 'success') {
            const resultArea = document.getElementById('result-area');
            resultArea.innerHTML = '';
            res.images.forEach(b64 => {
                const img = document.createElement('img');
                img.src = b64;
                img.className = 'result-img max-w-full rounded-lg shadow-lg border border-gray-200';
                img.onclick = () => openImageModal(b64);
                resultArea.appendChild(img);
            });
        } else {
            alert('❌ 错误: ' + res.msg);
        }
    });
}

function selectWorkflow(wf) {
    currentWorkflowId = wf.id;
    document.getElementById('welcome-screen').classList.add('hidden');
    document.getElementById('workspace').classList.remove('hidden');
    document.getElementById('current-title').innerText = wf.name;
    document.getElementById('current-desc').innerText = wf.meta.description || '';
    
    const form = document.getElementById('form-container');
    form.innerHTML = '';

    wf.meta.inputs.forEach(input => {
        const wrapper = document.createElement('div');
        const label = document.createElement('label');
        label.className = 'block text-xs font-bold text-gray-500 uppercase mb-1 tracking-wide';
        label.innerText = input.label;
        wrapper.appendChild(label);

        let field;
        if (input.type === 'image') {
            const container = document.createElement('div');
            container.className = 'space-y-2';
            field = document.createElement('input');
            field.type = 'hidden';
            field.id = `input-${input.key}`;
            const preview = document.createElement('img');
            preview.className = 'w-full h-40 object-contain bg-gray-100 border-2 border-dashed border-gray-300 rounded-lg hidden';
            const btn = document.createElement('button');
            btn.innerText = '📂 选择图片';
            btn.className = 'w-full py-2 bg-white border border-gray-300 text-gray-700 rounded hover:bg-gray-50 text-sm';
            btn.onclick = () => {
                pywebview.api.pick_image().then(res => {
                    if (res.status === 'success') {
                        field.value = res.server_filename;
                        preview.src = res.preview_url;
                        preview.classList.remove('hidden');
                        btn.innerText = '🔄 更换';
                    } else alert('上传失败: ' + res.msg);
                });
            };
            container.appendChild(preview);
            container.appendChild(btn);
            container.appendChild(field);
            wrapper.appendChild(container);
        } else if (input.type === 'textarea') {
            field = document.createElement('textarea');
            field.rows = 3;
            field.id = `input-${input.key}`;
            field.value = input.default;
            field.className = 'w-full border p-2 rounded text-sm outline-none resize-none';
            wrapper.appendChild(field);
        } else if (input.type === 'seed') {
            const box = document.createElement('div');
            box.className = 'flex gap-2';
            field = document.createElement('input');
            field.type = 'number';
            field.id = `input-${input.key}`;
            field.value = input.default;
            field.className = 'flex-1 border p-2 rounded text-sm outline-none';
            const randBtn = document.createElement('button');
            randBtn.innerText = '🎲';
            randBtn.className = 'px-3 bg-gray-100 border rounded hover:bg-gray-200';
            randBtn.onclick = () => { field.value = -1; };
            box.appendChild(field);
            box.appendChild(randBtn);
            wrapper.appendChild(box);
        } else {
            field = document.createElement('input');
            field.type = input.type === 'number' || input.type === 'slider' ? 'number' : 'text';
            field.id = `input-${input.key}`;
            field.value = input.default;
            field.className = 'w-full border p-2 rounded text-sm outline-none';
            wrapper.appendChild(field);
        }
        form.appendChild(wrapper);
    });
}

function openImageModal(src) {
    document.getElementById('modal-img').src = src;
    document.getElementById('image-modal').classList.remove('hidden');
}
function closeImageModal() {
    document.getElementById('image-modal').classList.add('hidden');
}
function saveImageViaPython() {
    const src = document.getElementById('modal-img').src;
    pywebview.api.save_image_to_disk(src).then(res => { if(res.status==='error') alert(res.msg); });
}
function copyImageToClipboard() {
    const src = document.getElementById('modal-img').src;
    fetch(src).then(r=>r.blob()).then(b=>navigator.clipboard.write([new ClipboardItem({'image/png':b})])).then(()=>alert('已复制'));
}
