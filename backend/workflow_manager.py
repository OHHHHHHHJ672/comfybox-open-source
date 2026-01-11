import os
import json
import random

class WorkflowManager:
    def __init__(self, workflows_dir="workflows"):
        # 获取当前运行目录的绝对路径，防止路径错乱
        base_dir = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
        self.workflows_dir = os.path.join(base_dir, workflows_dir)
        print(f"DEBUG: 正在扫描工作流目录: {self.workflows_dir}")

    def list_workflows(self):
        """扫描 workflows 文件夹下的子目录"""
        workflows = []
        
        if not os.path.exists(self.workflows_dir):
            print(f"ERROR: 找不到目录 {self.workflows_dir}")
            # 自动创建目录，避免报错
            os.makedirs(self.workflows_dir)
            return []
            
        # 遍历目录
        for d in os.listdir(self.workflows_dir):
            folder_path = os.path.join(self.workflows_dir, d)
            
            # 必须是文件夹
            if not os.path.isdir(folder_path):
                continue
                
            meta_path = os.path.join(folder_path, "meta.json")
            api_path = os.path.join(folder_path, "api.json")
            
            # 检查文件是否存在
            if os.path.exists(meta_path) and os.path.exists(api_path):
                try:
                    with open(meta_path, 'r', encoding='utf-8') as f:
                        meta = json.load(f)
                        workflows.append({"id": d, "name": meta.get("name", d), "meta": meta})
                        print(f"SUCCESS: 成功加载工作流 -> {d}")
                except Exception as e:
                    print(f"ERROR: 读取 {d}/meta.json 失败: {e}")
            else:
                print(f"WARNING: 文件夹 {d} 缺少 api.json 或 meta.json，跳过。")
                
        return workflows

    def process(self, workflow_id, user_inputs):
        path = os.path.join(self.workflows_dir, workflow_id, "api.json")
        meta_path = os.path.join(self.workflows_dir, workflow_id, "meta.json")
        
        with open(path, 'r', encoding='utf-8') as f:
            workflow = json.load(f)
        with open(meta_path, 'r', encoding='utf-8') as f:
            meta = json.load(f)

        for input_def in meta.get("inputs", []):
            key = input_def["key"]
            if key in user_inputs:
                value = user_inputs[key]
                if input_def["type"] == "seed" and (str(value) == "-1" or value == ""):
                    value = random.randint(1, 1000000000000000)
                if input_def["type"] == "number":
                    value = int(value)
                
                target_node = input_def["target_node_id"]
                target_field = input_def["target_field"]
                if target_node in workflow:
                    workflow[target_node]["inputs"][target_field] = value
                    
        return workflow