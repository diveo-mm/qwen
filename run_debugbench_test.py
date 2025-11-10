import json
import requests

API_URL = "http://127.0.0.1:8000/fix_whole_code"   # 服务器的地址
INPUT = r"C:\CodeQuadProjects\DebugBench\benchmark\cpp_other error.json"
OUTPUT = "my_plugin_results_coe_p.jsonl"


with open(INPUT, encoding="utf-8") as f_in, open(OUTPUT, "w", encoding="utf-8") as f_out:
    data = json.load(f_in)
    for item in data:
        buggy_code = item["buggy_code"]
        res = requests.post(API_URL, json={"code": buggy_code}).json()
        item["model_output"] = res["CodeResponse_code"]
        f_out.write(json.dumps(item, ensure_ascii=False) + "\n")

print("✅ 批量测试完成 → 输出文件：", OUTPUT)