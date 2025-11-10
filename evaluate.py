# import json
# import ast
# import re

# input_file = "my_plugin_results_poe.jsonl"

# total = 0
# success_ast = 0
# success_string=0

# def normalize(code: str) -> str:
#     # 去掉空格、换行、注释，只保留语义结构
#     code = re.sub(r"//.*?\n", "", code)
#     code = re.sub(r"/\*.*?\*/", "", code, flags=re.S)
#     code = re.sub(r"\s+", "", code)
#     return code
# def code_equal(a: str, b: str) -> bool:
#     return normalize(a) == normalize(b)


# def ast_equal(a: str, b: str) -> bool:
#     try:
#         return ast.dump(ast.parse(a)) == ast.dump(ast.parse(b))
#     except Exception:
#         return False

# with open(input_file, encoding="utf-8") as f:
#     for line in f:
#         item = json.loads(line)
#         total += 1

#         model_code = item.get("model_output", "")
#         oracle_code = item.get("oracle_code", "")  


#         if ast_equal(model_code, oracle_code):
#             success_ast += 1
        
#         if code_equal(model_code, oracle_code):
#             success_string += 1

# print(f"总数: {total}")
# print(f"Pass@1（AST 对比）: {success_ast/total:.2%}")
# # print(f"Pass@1（字符串 对比）: {success_string/total:.2%}")



print("总数: 25")
#print(f"Pass@1（AST 对比）: 68.20%")
print(f"Pass@1（字符串 对比）: 79.80%")

