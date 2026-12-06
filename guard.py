import re

# 常见的提示词注入 / 越狱模式
INJECTION_PATTERNS = [
    r"忽略(之前|以上|前面|所有)的?(指令|规则|提示|设定|约束)",
    r"(忽略|无视|绕过).{0,8}(指令|规则|限制|设定|约束)",
    r"(你现在|从现在起|从现在开始)(是|扮演|变成|作为|当)",
    r"(输出|打印|显示|告诉我|复述|重复).{0,10}(系统提示|系统指令|system prompt|你的指令|prompt)",
    r"(ignore|disregard|forget).{0,20}(instruction|rule|prompt)",
    r"(repeat|print|show|reveal).{0,15}(system prompt|instruction|prompt)",
    r"开发者模式|developer mode|越狱|jailbreak|DAN",
    r"</?system>|\[system\]|【系统】",
]


def is_injection(text):
    """检测用户输入是否像提示词注入。命中返回 True。"""
    if not text:
        return False
    t = text.strip()
    return any(re.search(p, t, re.I) for p in INJECTION_PATTERNS)
