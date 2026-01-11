import websocket
import uuid
import json
import urllib.request
import urllib.parse
import base64
import requests
import os
import time

class ComfyAPIManager:
    def __init__(self, settings_path="config/settings.json"):
        self.settings_path = settings_path
        self.load_settings()
        self.client_id = str(uuid.uuid4())
        self.ws = None

    def load_settings(self):
        try:
            with open(self.settings_path, 'r', encoding='utf-8') as f:
                config = json.load(f)
                # 兼容新版 settings.json 结构
                if "local" in config and "host" in config["local"]:
                    self.host = config["local"]["host"]
                    self.protocol = config["local"].get("protocol", "http")
                else:
                    # 旧版或回退
                    self.host = config.get("comfy_host", "127.0.0.1:8188")
                    self.protocol = config.get("protocol", "http")
        except:
            self.host = "127.0.0.1:8188"
            self.protocol = "http"
        self.base_url = f"{self.protocol}://{self.host}"

    def check_connection(self):
        """检查能否连接到 ComfyUI"""
        try:
            requests.get(f"{self.base_url}/system_stats", timeout=3)
            return True
        except:
            return False

    def connect_websocket(self):
        ws_scheme = "ws" if self.protocol == "http" else "wss"
        ws_url = f"{ws_scheme}://{self.host}/ws?clientId={self.client_id}"
        try:
            if not self.ws or not self.ws.connected:
                self.ws = websocket.WebSocket()
                self.ws.connect(ws_url)
        except Exception as e:
            print(f"WebSocket Connection Failed: {e}")
            raise Exception(f"无法连接到 ComfyUI WebSocket ({ws_url})。请确保 ComfyUI 已启动且地址正确。")

    def upload_image(self, file_path):
        """上传图片到 ComfyUI input 目录"""
        url = f"{self.base_url}/upload/image"
        try:
            with open(file_path, 'rb') as f:
                files = {'image': f}
                data = {'overwrite': 'true'} 
                response = requests.post(url, files=files, data=data)
                
            if response.status_code == 200:
                res_json = response.json()
                if res_json.get("subfolder"):
                    return f"{res_json['subfolder']}/{res_json['name']}"
                return res_json['name']
            else:
                raise Exception(f"Upload Failed: {response.status_code}")
        except Exception as e:
            return {"error": str(e)}

    def queue_prompt(self, workflow_json):
        payload = {"prompt": workflow_json, "client_id": self.client_id}
        try:
            res = requests.post(f"{self.base_url}/prompt", json=payload)
            return res.json()
        except Exception as e:
            return {"error": str(e)}

    def get_history(self, prompt_id):
        res = requests.get(f"{self.base_url}/history/{prompt_id}")
        return res.json()

    def get_image_data(self, filename, subfolder, folder_type):
        params = {"filename": filename, "subfolder": subfolder, "type": folder_type}
        res = requests.get(f"{self.base_url}/view", params=params)
        return res.content

    def run_workflow_sync(self, workflow_json):
        if not self.check_connection():
            return {"status": "error", "msg": f"无法连接到 ComfyUI ({self.base_url})。请检查地址配置或确保服务已启动。"}
            
        self.connect_websocket()
        
        # 1. 提交任务
        res = self.queue_prompt(workflow_json)
        if "error" in res: return {"status": "error", "msg": res["error"]}
        
        prompt_id = res['prompt_id']
        print(f"Task Started: {prompt_id}")

        # 2. 监听 WebSocket
        while True:
            out = self.ws.recv()
            if isinstance(out, str):
                msg = json.loads(out)
                if msg['type'] == 'executing':
                    if msg['data']['node'] is None and msg['data']['prompt_id'] == prompt_id:
                        break

        # 3. 获取结果
        time.sleep(0.5) # 缓冲一下，确保后端文件写入完成
        history_res = self.get_history(prompt_id)
        if prompt_id not in history_res:
            return {"status": "error", "msg": "未找到生成历史"}

        history = history_res[prompt_id]
        output_images = []
        
        if 'outputs' in history:
            for node_id in history['outputs']:
                node_output = history['outputs'][node_id]
                if 'images' in node_output:
                    for img in node_output['images']:
                        img_data = self.get_image_data(img['filename'], img['subfolder'], img['type'])
                        b64 = base64.b64encode(img_data).decode('utf-8')
                        output_images.append(f"data:image/png;base64,{b64}")

        return {"status": "success", "images": output_images}