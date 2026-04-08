import requests
import json


def check_vits_api():
    print("🕵️ 正在侦测 VITS API 接口结构...")
    try:
        # 1. 获取 Gradio 的配置信息
        url = "http://127.0.0.1:7860/config"
        res = requests.get(url, timeout=5)

        if res.status_code != 200:
            print(f"❌ 无法连接到网页，状态码: {res.status_code}")
            return

        config = res.json()
        print(f"✅ 连接成功！Gradio 版本: {config.get('version')}")
        print("-" * 40)

        # 2. 寻找“生成按钮”对应的函数
        # 通常 inputs 最多的那个函数就是 TTS 生成函数
        target_dep = None
        max_inputs = 0

        for dep in config["dependencies"]:
            # 寻找点击事件 (trigger: click)
            if dep.get("trigger") == "click":
                inputs = dep.get("inputs", [])
                if len(inputs) > max_inputs:
                    max_inputs = len(inputs)
                    target_dep = dep

        if not target_dep:
            print("❌ 未找到生成函数，请手动查看网页底部的 'View API'。")
            return

        print(f"🎯 找到主生成接口！")
        print(f"👉 服务器要求输入参数数量: 【 {len(target_dep['inputs'])} 个 】")
        print("-" * 40)

        # 3. 解析每个参数是什么
        components = config["components"]
        inputs_ids = target_dep["inputs"]

        for index, input_id in enumerate(inputs_ids):
            # 在组件列表中查找对应 ID 的组件
            comp = next((c for c in components if c["id"] == input_id), None)

            if comp:
                # 获取标签名 (label) 和类型 (type)
                props = comp.get("props", {})
                label = props.get("label", "无标签")
                elem_id = props.get("elem_id", "")
                comp_type = comp.get("type", "Unknown")

                # 打印详细信息
                print(f"参数 [{index}]:")
                print(f"  - 标签(Label): {label}")
                print(f"  - 类型(Type) : {comp_type}")
                if elem_id: print(f"  - 内部ID     : {elem_id}")

                # 智能提示
                if "text" in label.lower() or "文本" in label:
                    print("  💡 提示: 这里传 self.text")
                elif "character" in label.lower() or "speaker" in label.lower() or "角色" in label:
                    print("  💡 提示: 这里传 self.character (名字或ID)")
                elif "language" in label.lower() or "语言" in label:
                    print("  💡 提示: 这里传 self.language")
                elif "speed" in label.lower() or "scale" in label.lower() or "速度" in label:
                    print(f"  💡 提示: 这里传数字 (例如 {props.get('value', 1.0)})")

                print("-" * 20)
            else:
                print(f"参数 [{index}] ID: {input_id} (未找到组件定义)")

    except Exception as e:
        print(f"❌ 侦测失败: {e}")
        print("请确保 VITS 网页 http://127.0.0.1:7860 已经打开！")


if __name__ == "__main__":
    check_vits_api()