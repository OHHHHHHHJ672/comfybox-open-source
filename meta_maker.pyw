import tkinter as tk
from tkinter import ttk, filedialog, messagebox
import json
import os

class MetaMakerApp:
    def __init__(self, root):
        self.root = root
        self.root.title("ComfyUI Meta.json 生成器")
        self.root.geometry("1000x700")
        
        # 数据存储
        self.loaded_api_json = None
        self.generated_inputs = [] # 存储生成的配置项
        
        # === 布局 ===
        # 顶部：加载文件
        top_frame = tk.Frame(root, pady=10)
        top_frame.pack(fill=tk.X, padx=10)
        
        tk.Button(top_frame, text="📂 1. 打开 api.json 工作流文件", command=self.load_file, bg="#e1f5fe", height=2).pack(side=tk.LEFT, fill=tk.X, expand=True)
        
        # 中间：左右分栏
        paned_window = tk.PanedWindow(root, orient=tk.HORIZONTAL)
        paned_window.pack(fill=tk.BOTH, expand=True, padx=10, pady=5)
        
        # --- 左侧：节点树查看器 ---
        left_frame = tk.LabelFrame(paned_window, text="2. 选择节点和参数 (双击参数添加)")
        paned_window.add(left_frame, width=300)
        
        # 树状图
        self.tree = ttk.Treeview(left_frame, columns=("Type", "Value"), show="tree headings")
        self.tree.heading("#0", text="节点 / 参数名")
        self.tree.heading("Type", text="类型")
        self.tree.heading("Value", text="当前值 (参考)")
        self.tree.column("Type", width=80)
        self.tree.column("Value", width=100)
        
        scrollbar = ttk.Scrollbar(left_frame, orient="vertical", command=self.tree.yview)
        self.tree.configure(yscrollcommand=scrollbar.set)
        
        self.tree.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)
        scrollbar.pack(side=tk.RIGHT, fill=tk.Y)
        
        # 绑定点击事件
        self.tree.bind("<Double-1>", self.on_tree_double_click)

        # --- 右侧：编辑与预览 ---
        right_frame = tk.Frame(paned_window)
        paned_window.add(right_frame)
        
        # 编辑区
        edit_group = tk.LabelFrame(right_frame, text="3. 编辑配置项", padx=10, pady=10)
        edit_group.pack(fill=tk.X, pady=5)
        
        # 表单网格
        tk.Label(edit_group, text="显示标题 (Label):").grid(row=0, column=0, sticky="e")
        self.entry_label = tk.Entry(edit_group, width=30)
        self.entry_label.grid(row=0, column=1, sticky="w", padx=5, pady=2)
        
        tk.Label(edit_group, text="控件类型 (Type):").grid(row=1, column=0, sticky="e")
        self.combo_type = ttk.Combobox(edit_group, values=["text", "textarea", "number", "seed", "image", "slider"], width=27)
        self.combo_type.grid(row=1, column=1, sticky="w", padx=5, pady=2)
        
        tk.Label(edit_group, text="唯一Key (Key):").grid(row=0, column=2, sticky="e")
        self.entry_key = tk.Entry(edit_group, width=20)
        self.entry_key.grid(row=0, column=3, sticky="w", padx=5, pady=2)
        
        tk.Label(edit_group, text="默认值 (Default):").grid(row=1, column=2, sticky="e")
        self.entry_default = tk.Entry(edit_group, width=20)
        self.entry_default.grid(row=1, column=3, sticky="w", padx=5, pady=2)

        # 隐藏的关联信息
        tk.Label(edit_group, text="关联节点 ID:").grid(row=2, column=0, sticky="e")
        self.entry_node_id = tk.Entry(edit_group, state="readonly", width=10, bg="#f0f0f0")
        self.entry_node_id.grid(row=2, column=1, sticky="w", padx=5, pady=2)
        
        tk.Label(edit_group, text="关联字段:").grid(row=2, column=2, sticky="e")
        self.entry_target_field = tk.Entry(edit_group, state="readonly", width=20, bg="#f0f0f0")
        self.entry_target_field.grid(row=2, column=3, sticky="w", padx=5, pady=2)

        # 按钮区
        btn_frame = tk.Frame(edit_group)
        btn_frame.grid(row=3, column=0, columnspan=4, pady=10)
        tk.Button(btn_frame, text="⬇️ 添加到列表", command=self.add_item, bg="#c8e6c9", width=20).pack()

        # 列表区
        list_group = tk.LabelFrame(right_frame, text="4. 已生成的 inputs 列表 (预览)", padx=5, pady=5)
        list_group.pack(fill=tk.BOTH, expand=True)
        
        # 列表显示
        self.result_tree = ttk.Treeview(list_group, columns=("Label", "Type", "Node", "Field"), show="headings")
        self.result_tree.heading("Label", text="标题")
        self.result_tree.heading("Type", text="类型")
        self.result_tree.heading("Node", text="节点ID")
        self.result_tree.heading("Field", text="字段")
        self.result_tree.column("Label", width=120)
        self.result_tree.column("Type", width=80)
        self.result_tree.column("Node", width=50)
        self.result_tree.column("Field", width=100)
        self.result_tree.pack(fill=tk.BOTH, expand=True)
        
        # 删除按钮
        tk.Button(list_group, text="删除选中项", command=self.delete_item, fg="red").pack(anchor="e", pady=5)

        # 底部：保存
        bottom_frame = tk.Frame(root, pady=10)
        bottom_frame.pack(fill=tk.X, padx=10)
        
        tk.Label(bottom_frame, text="Meta文件名:").pack(side=tk.LEFT)
        self.entry_filename = tk.Entry(bottom_frame, width=20)
        self.entry_filename.insert(0, "Z-Image Turbo 生成")
        self.entry_filename.pack(side=tk.LEFT, padx=5)
        
        tk.Button(bottom_frame, text="💾 5. 保存 meta.json", command=self.save_file, bg="#ffecb3", height=2, width=20).pack(side=tk.RIGHT)

    def load_file(self):
        filename = filedialog.askopenfilename(filetypes=[("JSON Files", "*.json")])
        if not filename:
            return
            
        try:
            with open(filename, 'r', encoding='utf-8') as f:
                self.loaded_api_json = json.load(f)
            
            self.refresh_tree()
            messagebox.showinfo("成功", "工作流加载成功！请在左侧选择需要用户修改的参数。")
        except Exception as e:
            messagebox.showerror("错误", f"加载失败: {e}")

    def refresh_tree(self):
        # 清空树
        for item in self.tree.get_children():
            self.tree.delete(item)
            
        if not self.loaded_api_json:
            return

        # 遍历 API JSON
        # 结构通常是: "ID": { "class_type": "...", "_meta": {"title": "..."}, "inputs": {...} }
        for node_id, node_data in self.loaded_api_json.items():
            class_type = node_data.get("class_type", "Unknown")
            title = node_data.get("_meta", {}).get("title", class_type)
            
            # 创建节点父级
            node_item = self.tree.insert("", "end", text=f"[{node_id}] {title}", values=(class_type, ""))
            
            # 遍历 inputs
            inputs = node_data.get("inputs", {})
            for key, value in inputs.items():
                # 过滤掉链接类型的输入 (列表类型通常是链接 [id, slot])
                if isinstance(value, list):
                    continue
                
                # 判断大致类型
                val_type = type(value).__name__
                self.tree.insert(node_item, "end", text=key, values=(val_type, str(value)), tags=("param",))

    def on_tree_double_click(self, event):
        # 获取选中的项
        item_id = self.tree.selection()[0]
        item = self.tree.item(item_id)
        
        # 只有双击参数才有效 (没有子节点的项)
        if not self.tree.get_children(item_id):
            parent_id = self.tree.parent(item_id)
            if not parent_id: return # 双击了根节点
            
            parent_text = self.tree.item(parent_id, "text") # 格式如 "[3] KSampler"
            
            # 解析数据
            target_node_id = parent_text.split("]")[0].replace("[", "")
            target_field = item["text"]
            current_value = item["values"][1]
            
            # 自动填充表单
            self.fill_form(target_node_id, target_field, current_value)

    def fill_form(self, node_id, field, value):
        # 1. 填入隐藏ID
        self.entry_node_id.configure(state="normal")
        self.entry_node_id.delete(0, tk.END)
        self.entry_node_id.insert(0, node_id)
        self.entry_node_id.configure(state="readonly")
        
        self.entry_target_field.configure(state="normal")
        self.entry_target_field.delete(0, tk.END)
        self.entry_target_field.insert(0, field)
        self.entry_target_field.configure(state="readonly")
        
        # 2. 智能猜测
        self.entry_key.delete(0, tk.END)
        self.entry_key.insert(0, field) # Key 默认为字段名
        
        self.entry_label.delete(0, tk.END)
        self.entry_label.insert(0, field.capitalize()) # Label 默认为大写首字母
        
        self.entry_default.delete(0, tk.END)
        self.entry_default.insert(0, value)
        
        # 猜类型
        guess_type = "text"
        if "seed" in field.lower():
            guess_type = "seed"
            self.entry_default.delete(0, tk.END)
            self.entry_default.insert(0, "-1")
        elif "image" in field.lower():
            guess_type = "image"
        elif isinstance(value, (int, float)) or (isinstance(value, str) and value.isdigit()):
            guess_type = "number"
        elif "text" in field.lower() or len(str(value)) > 20:
            guess_type = "textarea"
            
        self.combo_type.set(guess_type)

    def add_item(self):
        node_id = self.entry_node_id.get()
        if not node_id:
            messagebox.showwarning("提示", "请先在左侧双击选择一个参数！")
            return
            
        item = {
            "key": self.entry_key.get(),
            "label": self.entry_label.get(),
            "type": self.combo_type.get(),
            "default": self.entry_default.get(),
            "target_node_id": node_id,
            "target_field": self.entry_target_field.get()
        }
        
        # 数字类型转换
        if item["type"] in ["number", "seed"]:
            try:
                item["default"] = int(float(item["default"]))
            except:
                pass # 保持原样

        self.generated_inputs.append(item)
        
        # 添加到预览列表
        self.result_tree.insert("", "end", values=(item["label"], item["type"], item["target_node_id"], item["target_field"]))
        
        # 清空表单
        self.entry_key.delete(0, tk.END)
        self.entry_label.delete(0, tk.END)

    def delete_item(self):
        selected = self.result_tree.selection()
        if not selected: return
        
        for item_id in selected:
            # 获取索引
            idx = self.result_tree.index(item_id)
            del self.generated_inputs[idx]
            self.result_tree.delete(item_id)

    def save_file(self):
        if not self.generated_inputs:
            messagebox.showwarning("空", "列表为空，请先添加配置项！")
            return
            
        file_path = filedialog.asksaveasfilename(defaultextension=".json", initialfile="meta.json", filetypes=[("JSON Files", "*.json")])
        if not file_path:
            return
            
        final_data = {
            "name": self.entry_filename.get(),
            "description": "Auto generated workflow config",
            "inputs": self.generated_inputs
        }
        
        try:
            with open(file_path, 'w', encoding='utf-8') as f:
                json.dump(final_data, f, indent=2, ensure_ascii=False)
            messagebox.showinfo("成功", f"meta.json 已保存到:\n{file_path}")
        except Exception as e:
            messagebox.showerror("保存失败", str(e))

if __name__ == "__main__":
    root = tk.Tk()
    app = MetaMakerApp(root)
    root.mainloop()