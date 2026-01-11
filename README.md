# ComfyBox (Open Source Edition)

**ComfyBox** 是一个轻量级、现代化的 [ComfyUI](https://github.com/comfyanonymous/ComfyUI) 桌面启动器。它通过简洁的 Web 界面，将复杂的 ComfyUI 节点工作流封装为简单的表单，让没有节点基础的用户也能轻松生成图片。

## ✨ 功能特点

*   **极简界面**：告别复杂的连线，通过直观的表单调整参数。
*   **工作流管理**：自动扫描 `workflows` 目录，一键切换不同风格。
*   **本地直连**：直接通过 WebSocket 连接本地运行的 ComfyUI 后端，速度快，无延迟。
*   **开源透明**：代码完全开源，基于 Python + PyWebview 构建。

## 🛠️ 安装与运行

### 前置要求

1.  请确保你已经安装并启动了 [ComfyUI](https://github.com/comfyanonymous/ComfyUI)。
2.  确保本机已安装 Python 3.10+。

### 步骤

1.  克隆本项目：
    ```bash
    git clone https://github.com/OHHHHHHHJ672/comfybox-open-source.git
    cd comfybox-open-source
    ```

2.  安装依赖：
    ```bash
    pip install -r requirements.txt
    ```

3.  配置：
    *   将 `config/settings.example.json` 重命名为 `config/settings.json`。
    *   如有需要，修改其中的 `host` 字段（默认为 `127.0.0.1:8188`）。

4.  运行：
    ```bash
    # 方式 A：直接运行脚本
    python main.pyw
    
    # 方式 B：双击 run.bat (Windows)
    ```

## 📂 目录结构

*   `backend/`: 后端逻辑，负责与 ComfyUI 通信。
*   `gui/`: 前端界面代码 (HTML/JS/CSS)。
*   `workflows/`: 存放工作流配置。
    *   每个工作流是一个文件夹，包含 `api.json` (工作流数据) 和 `meta.json` (界面表单定义)。

## 🤝 社区与支持

欢迎加入我们的 QQ 交流群，获取最新动态或寻求帮助：

<div align="center">
    <img src="assets/qq_group.jpg" width="250" alt="ComfyBox 交流群">
    <p>群号：695082448</p>
</div>

## 📝 许可证

本项目采用 [MIT License](LICENSE) 开源许可证。

---

**注意**：本项目仅为 ComfyUI 的第三方客户端，不包含 ComfyUI 核心代码。使用前请确保你拥有合法的 ComfyUI 运行环境。
