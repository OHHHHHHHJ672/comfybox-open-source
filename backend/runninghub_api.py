import time
import json
import requests
import base64

class RunningHubManager:
    def __init__(self, settings_path="config/settings.json"):
        self.settings_path = settings_path
        self.load_settings()

    def load_settings(self):
        try:
            with open(self.settings_path, 'r', encoding='utf-8') as f:
                data = json.load(f)
                cloud_cfg = data.get("cloud", {})
                self.api_key = cloud_cfg.get("api_key", "")
                self.base_url = "https://www.runninghub.cn"
        except:
            self.api_key = ""
            self.base_url = "https://www.runninghub.cn"

    def _get_headers(self):
        return {
            "Content-Type": "application/json",
            "Host": "www.runninghub.cn"
        }

    # --- 核心：发起任务 ---
    def run_workflow_sync(self, workflow_json):
        if not self.api_key:
            return {"status": "error", "msg": "未配置 API Key，请在设置中填写"}

        create_url = f"{self.base_url}/task/openapi/create"
        
        # 将 JSON 对象转为字符串
        workflow_str = json.dumps(workflow_json)
        
        payload = {
            "apiKey": self.api_key,
            # [核心修复] 必须添加 workflowId，哪怕填 "0" 或任意值
            "workflowId": "0", 
            "workflow": workflow_str, 
            "usePersonalQueue": False
        }

        try:
            print("[RunningHub] 正在提交任务...")
            res = requests.post(create_url, headers=self._get_headers(), json=payload)
            res_json = res.json()
            
            # 增加详细的错误打印，方便调试
            if res_json.get("code") != 0:
                print(f"[RunningHub Error] Code: {res_json.get('code')}, Msg: {res_json.get('msg')}")
                return {"status": "error", "msg": f"提交失败: {res_json.get('msg')}"}

            task_id = str(res_json["data"]["taskId"])
            print(f"[RunningHub] 任务提交成功，ID: {task_id}")

            # 2. 轮询状态
            return self._poll_task_result(task_id)

        except Exception as e:
            return {"status": "error", "msg": f"网络请求异常: {str(e)}"}

    # --- 内部：轮询结果 ---
    def _poll_task_result(self, task_id):
        # 查询生成结果接口
        query_url = f"{self.base_url}/task/openapi/outputs" 
        
        # 最多轮询 60 次 (约 2 分钟)，防止死循环
        for _ in range(60):
            time.sleep(2) 
            try:
                payload = {
                    "apiKey": self.api_key,
                    "taskId": task_id
                }
                res = requests.post(query_url, headers=self._get_headers(), json=payload)
                data = res.json()

                if data.get("code") != 0:
                     # 某些情况下查不到可能是在排队，暂时忽略错误继续查
                     continue

                task_data = data.get("data", {})
                status = task_data.get("status") # 注意：RunningHub 返回的状态字段可能是 status 或 taskStatus

                print(f"[RunningHub] 任务 {task_id} 状态: {status}")

                if status == "SUCCESS":
                    return self._download_results(task_data)
                
                elif status == "FAILED":
                    return {"status": "error", "msg": "云端任务执行失败 (FAILED)"}
                
                # 其他状态 (QUEUED, RUNNING) 继续循环
            except Exception as e:
                print(f"[RunningHub] 轮询异常: {e}")
                time.sleep(1)
        
        return {"status": "error", "msg": "任务超时，请稍后在 RunningHub 官网查看"}

    # --- 内部：下载并转 Base64 ---
    def _download_results(self, task_data):
        outputs = []
        # 兼容处理：获取 outputs 列表
        file_list = []
        if isinstance(task_data, list):
            file_list = task_data
        elif isinstance(task_data, dict):
            file_list = task_data.get("outputs", [])
        
        if not file_list:
             return {"status": "error", "msg": "任务成功但未返回图片数据"}

        for item in file_list:
            file_url = item.get("fileUrl")
            if file_url:
                try:
                    print(f"[RunningHub] 下载图片: {file_url}")
                    img_res = requests.get(file_url, timeout=10)
                    b64 = base64.b64encode(img_res.content).decode('utf-8')
                    outputs.append(f"data:image/png;base64,{b64}")
                except Exception as e:
                    print(f"下载图片失败: {e}")
        
        if not outputs:
            return {"status": "error", "msg": "图片下载失败"}
            
        return {"status": "success", "images": outputs}

    # --- 上传资源 ---
    def upload_image(self, file_path):
        upload_url = f"{self.base_url}/task/openapi/upload/file" 
        try:
            with open(file_path, 'rb') as f:
                # 这里的参数名根据 RunningHub 文档通常是 'file'
                files = {'file': f}
                # apiKey 放在 data 里
                data = {'apiKey': self.api_key}
                
                res = requests.post(upload_url, files=files, data=data)
                
            res_json = res.json()
            if res_json.get("code") == 0:
                # 返回 fileKey 用于填入 workflow
                return res_json["data"]["fileKey"]
            else:
                return {"error": f"Cloud Upload Failed: {res_json.get('msg')}"}
        except Exception as e:
            return {"error": str(e)}