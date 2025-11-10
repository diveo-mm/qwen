from fastapi import FastAPI
from pydantic import BaseModel
from typing import Optional, List ,Dict
import dashscope
import re
import json

# ----------- FastAPI 应用 -----------
app = FastAPI(title="CodeQuadAI", description="代码修复、补全与对话接口")

# 配置通义 API key
DASHSCOPE_API_KEY = "sk-3d706c422488493dbfc9d3cc68623732"
dashscope.api_key = DASHSCOPE_API_KEY

# ----------- 公共函数：清理 Markdown -----------
def clean_markdown(text: str) -> str:
    text = re.sub(r"^```(?:\w+)?\n?", "", text)
    text = re.sub(r"\n?```$", "", text)
    return text.strip()

# ----------- 数据模型 -----------
class CodeRequest(BaseModel):
    code: str
    instruction: Optional[str] = None

class CodeResponse(BaseModel):
    CodeResponse_code: str

class ChatRequest(BaseModel):
    messages: List[dict]
    project_context: Optional[Dict[str, str]] = None  # ✅ 新增

class ChatResponse(BaseModel):
    reply: str

# ----------- 代码修复 Agent -----------
@app.post("/fix_code", response_model=CodeResponse)
def fix_code(request: CodeRequest):
    prompt = request.instruction or "请帮我修复这段代码的选中部分，只修改标记中的内容"
    
    messages = [
        {"role": "system", "content": "你是专业的代码修复助手。"},
        {
            "role": "user",
            "content": (
                "下面的代码片段包含需要修复的部分，"
                "用 <<<<AI_TARGET_START>>>> 和 <<<<AI_TARGET_END>>>> 标记选中行。\n\n"
                f"{request.code}\n\n"
                "请只返回标记区域内的修改结果，不要返回其他行、函数或类，"
                "也不要返回解释或额外上下文。只输出选中行修改后的代码。"
            )
        }
    ]
    
    try:
        response = dashscope.Generation.call(
            model="qwen3-coder-480b-a35b-instruct",
            messages=messages
        )
        fixed_code = clean_markdown(response.output["choices"][0]["message"]["content"])
    except Exception as e:
        fixed_code = f"调用失败: {str(e)}"

    return CodeResponse(CodeResponse_code=fixed_code)


# ----------- 代码补全 Agent -----------
@app.post("/complete_code", response_model=CodeResponse)
def complete_code(request: CodeRequest):
    prompt = request.instruction or "请帮我补全选中行，只返回选中部分"
    
    messages = [
        {"role": "system", "content": "你是专业的代码补全助手。"},
        {
            "role": "user",
            "content": (
                "下面的代码片段包含需要补全的部分，"
                "用 <<<<AI_TARGET_START>>>> 和 <<<<AI_TARGET_END>>>> 标记选中行。\n\n"
                f"{request.code}\n\n"
                "请只返回标记区域内的补全结果，不要返回其他行、函数或类，"
                "也不要返回解释或额外上下文。只输出选中行修改后的代码。"
            )
        }
    ]
    
    try:
        response = dashscope.Generation.call(
            model="qwen3-coder-480b-a35b-instruct",
            messages=messages
        )
        completed_code = clean_markdown(response.output["choices"][0]["message"]["content"])
    except Exception as e:
        completed_code = f"调用失败: {str(e)}"

    return CodeResponse(CodeResponse_code=completed_code)

# ----------- AI 对话 Agent -----------
@app.post("/chat", response_model=ChatResponse)
def chat(request: ChatRequest):
    try:
        context_summary = ""
        if request.project_context:
            # 简化上下文为字符串（避免token爆炸）
            file_list = list(request.project_context.keys())[:50]
            context_summary = "\n\n".join(
                [f"/* {f} */\n{request.project_context[f]}" for f in file_list]
            )

        # 把上下文注入第一条用户消息前
        messages = request.messages.copy()
        if context_summary:
            messages.insert(0, {
                "role": "system",
                "content": f"以下是项目的部分代码上下文（供你参考）：\n{context_summary}"
            })

        response = dashscope.Generation.call(
            model="qwen3-coder-480b-a35b-instruct",
            messages=messages
        )
        reply = clean_markdown(response.output["choices"][0]["message"]["content"])
    except Exception as e:
        reply = f"调用失败: {str(e)}"

    return ChatResponse(reply=reply)


# ----------- 智能自动识别修改区域 + 解释 -----------
@app.post("/analyze_and_edit")
def analyze_and_edit(request: dict):
    """
    接收用户消息 + 项目上下文，自动决定修改的文件与范围。
    输入：
    {
        "project_context": { "file1.py": "内容", "src/api/user.js": "内容" },
        "messages": [ { "role": "user", "content": "请优化用户登录接口" } ]
    }
    """
    project_context = request.get("project_context", {})
    messages = request.get("messages", [])

    context_summary = "\n\n".join([
        f"📄 文件: {fname}\n```{content[:2000]}```"
        for fname, content in list(project_context.items())[:100]  # 限制最多100个文件
    ])

    system_prompt = f"""
你是VSCode智能代码助手。
用户会给出一个自然语言需求。
你会阅读项目上下文（多个文件），分析应修改的文件、行号及替换的新代码。
请以JSON格式返回：
{{
  "file": "要修改的文件相对路径",
  "start_line": 数字,
  "end_line": 数字,
  "new_code": "替换的新内容",
  "explanation": "修改的原因或逻辑说明"
}}
如果无法确定，请返回 {{"file": null, "explanation": "原因"}}。

以下是项目主要文件内容：
{context_summary}
"""

    try:
        response = dashscope.Generation.call(
            model="qwen3-coder-480b-a35b-instruct",
            messages=[{"role": "system", "content": system_prompt}] + messages
        )

        content = clean_markdown(response.output["choices"][0]["message"]["content"])
        match = re.search(r"\{[\s\S]+\}", content)
        result = json.loads(match.group(0)) if match else {"file": None, "explanation": "AI未返回结构化JSON"}
    except Exception as e:
        result = {"file": None, "explanation": f"调用失败: {str(e)}"}

    return result






# def is_valid_python(code: str) -> bool:
#     try:
#         compile(code, "<string>", "exec")
#         return True
#     except SyntaxError:
#         return False



# @app.post("/fix_whole_code", response_model=CodeResponse)
# def fix_whole_code(request: CodeRequest):
#     messages = [
#         {"role": "system", "content": "你是专业的代码修复助手。请直接修复以下代码中的 bug，保持原来的风格和结构，不要重写，不要添加功能。  请只返回标记区域内的修改结果，不要返回其他行、函数或类，""也不要返回解释或额外上下文。只输出选中行修改后的代码。"},
#         {"role": "user", "content": request.code}
#     ]
    
#     candidates = []
#     try:
#         # 多候选生成
#         for _ in range(3):  # 生成 3 个候选
#             response = dashscope.Generation.call(
#                 model="qwen3-coder-480b-a35b-instruct",
#                 messages=messages,
#                 temperature=0  # 低温度生成，提高稳定性
#             )
#             fixed_code = clean_markdown(response.output["choices"][0]["message"]["content"])
#             if is_valid_python(fixed_code):
#                 candidates.append(fixed_code)
        
#         if candidates:
#             # 可以直接返回第一个合法候选，或者根据 AST 比对/测试筛选
#             fixed = candidates[0]
#         else:
#             fixed = "无法生成合法的修复代码"
#     except Exception as e:
#         fixed = f"调用失败: {str(e)}"

#     return CodeResponse(CodeResponse_code=fixed)





# # ---------- 修复接口（不校验 + 单次生成） ----------
# @app.post("/fix_whole_code", response_model=CodeResponse)
# def fix_whole_code(request: CodeRequest):
#     messages = [
#         {"role": "system", "content": (
#             "你是专业的代码修复助手。请直接修复以下代码中的 bug，保持原来的风格和结构，"
#             "不要重写，不要添加功能。返回整段修改之后的代码，不要返回额外行、函数或类，"
#             "也不要返回解释或额外上下文。")},
#         {"role": "user", "content": request.code}
#     ]
    
#     try:
#         response = dashscope.Generation.call(
#             model="qwen3-coder-480b-a35b-instruct",
#             messages=messages,
#             temperature=0
#         )
#         fixed_code = response.output["choices"][0]["message"].get("content", "")
#         if fixed_code:
#             fixed_code = clean_markdown(fixed_code)
#         else:
#             fixed_code = "无法生成修复代码"
#     except Exception as e:
#         fixed_code = f"调用失败: {str(e)}"

#     return CodeResponse(CodeResponse_code=fixed_code)






# ----------- 工具函数 -----------
def clean_model_output(text: str) -> str:
    """
    清理模型返回内容，例如去掉 Markdown 或多余空行
    """
    if not text:
        return ""
    # 去掉 ``` 和语言标识
    if text.startswith("```") and text.endswith("```"):
        text = "\n".join(text.strip("`").split("\n")[1:])
    return text.strip()

# ----------- API 接口 -----------
@app.post("/fix_whole_code", response_model=CodeResponse)
def fix_whole_code(request: CodeRequest):
    # 系统提示，可以根据 instruction 指定语言
    lang_hint = f"语言未知"
    if request.instruction:
        lang_hint = request.instruction

    messages = [
        {"role": "system", "content": (
            f"你是专业的代码修复助手。请直接修复以下 {lang_hint} 代码中的 bug，"
            "保持原来的风格和结构，不要重写，不要添加功能。"
            "返回整段修改之后的代码，不要返回额外行、函数或类，也不要返回解释或额外上下文。")},
        {"role": "user", "content": request.code}
    ]

    try:
        response = dashscope.Generation.call(
            model="qwen3-coder-plus",
            messages=messages,
            temperature=0  # 低温度生成，提高稳定性
        )

        # 安全获取返回
        choices = response.output.get("choices", [])
        if choices and choices[0].get("message"):
            fixed_code = choices[0]["message"].get("content", "")
            fixed_code = clean_model_output(fixed_code) or "无法生成修复代码"
        else:
            fixed_code = "无法生成修复代码"

    except Exception as e:
        fixed_code = f"调用失败: {str(e)}"

    return CodeResponse(CodeResponse_code=fixed_code)
