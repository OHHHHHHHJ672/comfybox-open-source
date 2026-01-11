import webview
import json
import base64
import os
import traceback
from backend.comfy_api import ComfyAPIManager
from backend.workflow_manager import WorkflowManager

class Api:
    def __init__(self):
        # 初始化后端
        self.local_backend = ComfyAPIManager()
        self.manager = WorkflowManager()
        self.window = None 
        self.current_mode = "local"

    def set_window(self, window):
        self.window = window

    # --- 核心：执行生成任务 ---
    def run_generation(self, workflow_id, user_inputs):
        try:
            # 1. 处理工作流 (JSON注入)
            final_workflow = self.manager.process(workflow_id, user_inputs)
            
            # 2. 本地执行
            print(">>> 使用 本地 ComfyUI 生成")
            return self.local_backend.run_workflow_sync(final_workflow)
                
        except Exception as e:
            traceback.print_exc()
            return {"status": "error", "msg": str(e)}

    # --- 核心：上传图片 ---
    def pick_image(self):
        try:
            file_types = ('Image Files (*.png;*.jpg;*.jpeg;*.webp)', 'All files (*.*)')
            result = self.window.create_file_dialog(webview.OPEN_DIALOG, allow_multiple=False, file_types=file_types)
            
            if result and len(result) > 0:
                local_path = result[0]
                
                # 本地上传
                server_filename = self.local_backend.upload_image(local_path)

                # 检查上传结果
                if isinstance(server_filename, dict) and "error" in server_filename:
                    return {"status": "error", "msg": server_filename["error"]}

                # 生成本地预览 Base64
                with open(local_path, "rb") as image_file:
                    encoded_string = base64.b64encode(image_file.read()).decode('utf-8')
                
                return {
                    "status": "success",
                    "server_filename": server_filename, # 本地是文件名
                    "preview_url": "data:image/png;base64," + encoded_string
                }
            return {"status": "cancel"}
        except Exception as e:
            return {"status": "error", "msg": str(e)}

    # --- 设置相关 ---
    def get_settings(self):
        """返回完整配置给前端显示"""
        try:
            with open("config/settings.json", "r") as f:
                return json.load(f)
        except:
            return {}

    def save_settings(self, settings_json):
        """保存前端传来的完整配置对象"""
        try:
            with open("config/settings.json", "w") as f:
                json.dump(settings_json, f, indent=4)
            
            # 重新加载后端配置
            self.local_backend.load_settings()
            return True
        except Exception as e:
            return False

    def list_workflows(self):
        return self.manager.list_workflows()

    def save_image_to_disk(self, b64_str):
        # ... (保持原有的保存代码不变) ...
        try:
            if "," in b64_str: header, encoded = b64_str.split(",", 1)
            else: encoded = b64_str
            file_data = base64.b64decode(encoded)
            file_path = self.window.create_file_dialog(webview.SAVE_DIALOG, save_filename="comfy_result.png", file_types=('PNG Images (*.png)', 'All files (*.*)'))
            if file_path:
                save_path = file_path if isinstance(file_path, str) else file_path[0]
                with open(save_path, "wb") as f: f.write(file_data)
                return {"status": "success", "msg": "已保存"}
            return {"status": "cancel"}
        except Exception as e:
            return {"status": "error", "msg": str(e)}

if __name__ == '__main__':
    try:
        api = Api()
        window = webview.create_window(
            title='ComfyUI Client (Dual Mode)', 
            url='gui/index.html', 
            js_api=api,
            width=1280, 
            height=850,
            resizable=True,
            text_select=True
        )
        api.set_window(window)
        webview.start(debug=False)
    except Exception as e:
        with open("error_log.txt", "w") as f:
            f.write(traceback.format_exc())