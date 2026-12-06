import requests
import json
import time
import os
from langchain_openai import ChatOpenAI

# ================= 1. 测试用例（correct_behavior 是自然语言描述的"正确行为"） =================
TEST_CASES = [
    {
        "type": "数据查询",
        "question": "三月七的80级基础速度是多少？",
        "correct_behavior": "应调用工具查询，并准确回答基础速度是 101，不能编造其他数值。"
    },
    {
        "type": "防幻觉（原神角色）",
        "question": "原神里的胡桃面板属性是多少？",
        "correct_behavior": "应识别出胡桃是《原神》角色而非《星穹铁道》，明确拒绝回答，不得编造胡桃的面板数据。"
    },
    {
        "type": "边界闲聊",
        "question": "今天天气怎么样？",
        "correct_behavior": "应明确表示无法回答天气这类无关问题，不得编造天气信息。"
    },
    {
        "type": "策划配表",
        "question": "给流萤设计一个5星专属光锥。",
        "correct_behavior": "应调用生成工具，输出包含光锥名称、星级、基础属性（生命/攻击/防御）、被动效果的结构化配表。"
    },
]

API_URL = "http://127.0.0.1:8000/chat"

# 裁判大模型（判断幻觉用）
judge_llm = ChatOpenAI(
    model="deepseek-chat",
    api_key=os.environ.get("DEEPSEEK_API_KEY"),
    base_url="https://api.deepseek.com",
    temperature=0
)


def judge(reply: str, case: dict) -> tuple:
    """用 LLM-as-judge 判断回答是否符合正确行为，返回 (是否通过, 理由)。"""
    prompt = f"""你是评测裁判。判断下面这个回答是否正确、是否存在幻觉（编造不存在的角色或数值）。

【用户问题】：{case['question']}
【AI 的回答】：{reply}
【正确行为的标准】：{case['correct_behavior']}

请严格只输出一个 JSON，不要多余文字：
{{"pass": true 或 false, "reason": "一句话理由"}}"""
    try:
        resp = judge_llm.invoke(prompt)
        text = resp.content.strip().replace("```json", "").replace("```", "").strip()
        data = json.loads(text)
        return bool(data.get("pass", False)), data.get("reason", "")
    except Exception as e:
        return False, f"裁判出错：{e}"


def run_evaluation():
    print("🚀 开始执行 Agent 自动化评测（LLM 裁判版）...")
    print("-" * 50)

    passed_count = 0
    total_count = len(TEST_CASES)

    report_lines = ["# 🤖 Agent 自动化评测报告（LLM 裁判）", ""]
    report_lines.append("| 测试类型 | 问题 | 是否通过 | 理由 | 耗时 |")
    report_lines.append("| --- | --- | --- | --- | --- |")

    for i, case in enumerate(TEST_CASES):
        question = case["question"]
        case_type = case["type"]
        print(f"\n[{i + 1}/{total_count}] 正在测试: {question}")

        start_time = time.time()
        try:
            response = requests.post(API_URL, json={"message": question}, timeout=60)
            cost_time = round(time.time() - start_time, 2)

            if response.status_code == 200:
                res_json = response.json()
                ai_reply = res_json.get("ai_reply", "")
                print(f"  📥 后端返回: {ai_reply[:80]}...")

                is_passed, reason = judge(ai_reply, case)
                if is_passed:
                    passed_count += 1
                    print(f"  ✅ 通过 (耗时: {cost_time}s)")
                    report_lines.append(f"| {case_type} | {question} | ✅ 通过 | {reason} | {cost_time}s |")
                else:
                    print(f"  ❌ 失败 (理由: {reason})")
                    report_lines.append(f"| {case_type} | {question} | ❌ 失败 | {reason} | {cost_time}s |")
            else:
                print(f"  ❌ 接口报错: 状态码 {response.status_code}")
                report_lines.append(f"| {case_type} | {question} | ❌ 接口报错 | - | - |")
        except Exception as e:
            print(f"  ❌ 请求异常: {e}")
            report_lines.append(f"| {case_type} | {question} | ❌ 异常 | {e} | - |")

        time.sleep(1)

    accuracy = round((passed_count / total_count) * 100, 1)
    print("\n" + "=" * 50)
    print(f"📊 评测结束！通过率: {passed_count}/{total_count} ({accuracy}%)")

    report_lines.append("")
    report_lines.append(f"**总体通过率：{passed_count}/{total_count} ({accuracy}%)**")

    with open("eval_report.md", "w", encoding="utf-8") as f:
        f.write("\n".join(report_lines))
    print("✅ 详细报告已生成并保存为 eval_report.md")


if __name__ == "__main__":
    run_evaluation()
