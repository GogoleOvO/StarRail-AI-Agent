import os
import json
from langchain_openai import ChatOpenAI


def make_plan(question: str):
    """让 LLM 先出执行计划：复合问题拆成 3-5 步，简单问题返回空列表。"""
    prompt = f"""你是《崩坏：星穹铁道》攻略助手的任务规划器。判断用户问题是否需要多步查询，给出执行计划。

可用工具：
- get_character_basic_stats(角色名)：查角色面板属性
- get_character_skills(角色名)：查技能倍率
- get_character_constellations(角色名)：查星魂
- search_game_guide(角色名, 分类)：查攻略（分类：推荐光锥 / 推荐遗器 / 推荐配队 / 角色背景）

规则：
- 简单问题（如"某某速度多少""某某技能是什么"）→ 不需要多步，steps 输出 []
- 复合问题（如"给某某完整养成方案""某某怎么养"）→ 拆成 3-5 步，每步写清要查什么

只输出一个 JSON，不要多余文字：{{"steps": ["步骤1", "步骤2"]}}

用户问题：{question}"""
    try:
        llm = ChatOpenAI(model="deepseek-chat", api_key=os.environ.get("DEEPSEEK_API_KEY"),
                         base_url="https://api.deepseek.com", temperature=0)
        resp = llm.invoke(prompt)
        text = resp.content.strip().replace("```json", "").replace("```", "").strip()
        data = json.loads(text)
        steps = data.get("steps", [])
        return steps if isinstance(steps, list) else []
    except Exception:
        return []
