import os
import json
import re
from typing import TypedDict, Annotated
from pydantic import BaseModel, Field
from langchain_openai import ChatOpenAI, OpenAIEmbeddings
from langchain_core.tools import tool
from langchain_chroma import Chroma
from langgraph.graph import StateGraph, END
from langgraph.graph.message import add_messages
from langgraph.prebuilt import ToolNode

# ================= 路径 =================
BASE_DIR = os.path.dirname(os.path.abspath(__file__))
DATA_PATH = os.path.join(BASE_DIR, "..", "clean_message", "characters_clean_04.json")
CHROMA_PATH = os.path.join(BASE_DIR, "chroma_guides_db")


# ================= 策划模式数据结构校验 =================
class LightConeStats(BaseModel):
    hp: int
    atk: int
    def_: int = Field(alias="def")


class LightConeConfig(BaseModel):
    light_cone_id: str
    name: str
    rarity: int
    path: str
    base_stats: LightConeStats
    passive_desc: str
    passive_values: list[float]
    status: str = "pending_review"


# ================= 核心工具定义 =================
@tool
def get_character_basic_stats(character_name: str) -> str:
    """查询星铁角色的基础档案和满级属性面板。"""
    try:
        with open(DATA_PATH, "r", encoding="utf-8") as f:
            chars = json.load(f)
        clean_query = character_name.replace("·", "").replace(" ", "").strip()
        for char in chars:
            db_name = char.get("name", "")
            if clean_query == db_name.replace("·", "").replace(" ", "").strip():
                return f"角色：{db_name} ({char.get('rarity')}星)\n命途：{char.get('path_cn')}\n属性：{char.get('element_cn')}\n{char.get('level_80_stats', '')}"
        return f"系统提示：未找到名为 {character_name} 的角色。"
    except Exception as e:
        return f"系统提示：查询失败：{e}"


@tool
def get_character_skills(character_name: str) -> str:
    """查询星铁角色的技能与天赋倍率。"""
    try:
        with open(DATA_PATH, "r", encoding="utf-8") as f:
            chars = json.load(f)
        clean_query = character_name.replace("·", "").replace(" ", "").strip()
        for char in chars:
            db_name = char.get("name", "")
            if clean_query == db_name.replace("·", "").replace(" ", "").strip():
                return f"【{db_name} 技能】\n{char.get('skills', '')}"
        return f"系统提示：未找到名为 {character_name} 的角色。"
    except Exception as e:
        return f"系统提示：查询失败：{e}"


@tool
def get_character_constellations(character_name: str) -> str:
    """查询星铁角色的星魂（命座）效果。"""
    try:
        with open(DATA_PATH, "r", encoding="utf-8") as f:
            chars = json.load(f)
        clean_query = character_name.replace("·", "").replace(" ", "").strip()
        for char in chars:
            db_name = char.get("name", "")
            if clean_query == db_name.replace("·", "").replace(" ", "").strip():
                return f"【{db_name} 星魂】\n{char.get('ranks', '')}"
        return f"系统提示：未找到名为 {character_name} 的角色。"
    except Exception as e:
        return f"系统提示：查询失败：{e}"


@tool
def search_game_guide(character_name: str, category: str) -> str:
    """查询星铁角色的攻略。category 只能填：推荐光锥、推荐遗器、推荐配队、角色背景。"""
    valid_categories = ["推荐光锥", "推荐遗器", "推荐配队", "角色背景"]
    if category not in valid_categories: return f"系统提示：category 是错误的！"
    try:
        embed = OpenAIEmbeddings(model="text-embedding-v3", api_key=os.environ.get("ALY_API_KEY"),
                                 base_url="https://dashscope.aliyuncs.com/compatible-mode/v1",
                                 check_embedding_ctx_length=False)
        vector_store = Chroma(collection_name="game_guides", embedding_function=embed, persist_directory=CHROMA_PATH)
        filter_dict = {"$and": [{"character": character_name}, {"category": category}]}
        results = vector_store.similarity_search(f"{character_name} {category}", k=3, filter=filter_dict)
        if not results: return f"系统提示：未找到【{character_name}】的【{category}】数据。"
        return "\n\n".join([doc.page_content for doc in results])
    except Exception as e:
        return f"系统提示：搜索失败：{e}"


@tool
def get_all_character_names() -> str:
    """获取数据库中所有角色的名字列表。"""
    try:
        with open(DATA_PATH, "r", encoding="utf-8") as f:
            chars = json.load(f)
        return f"角色名单：{', '.join([c.get('name') for c in chars if c.get('name')])}"
    except Exception as e:
        return f"获取失败：{e}"


@tool
def generate_character_signature_light_cone(character_name: str, rarity: int, design_desc: str = "无特殊要求") -> str:
    """【策划模式】根据角色名和星级，自动查库分析机制，生成专属光锥配表。"""
    target_path = None
    target_skills = None
    real_name = character_name
    try:
        with open(DATA_PATH, "r", encoding="utf-8") as f:
            chars = json.load(f)
        clean_query = character_name.replace("·", "").replace(" ", "").strip()
        for char in chars:
            db_name = char.get("name", "")
            if clean_query == db_name.replace("·", "").replace(" ", "").strip():
                target_path = char.get("path_cn")
                target_skills = char.get("skills", "")
                real_name = db_name
                break
    except Exception as e:
        return f"❌ 读取角色库失败：{e}"
    if not target_path: return f"❌ 未找到角色 {character_name}，请确认名字。"

    PATH_BASE_STATS = {"毁灭": "生命 1058，攻击 529，防御 396", "巡猎": "生命 846，攻击 582，防御 396",
                       "智识": "生命 846，攻击 582，防御 396", "同谐": "生命 952，攻击 476，防御 463",
                       "虚无": "生命 952，攻击 476，防御 463", "存护": "生命 1058，攻击 423，防御 529",
                       "丰饶": "生命 1164，攻击 423，防御 463", "记忆": "生命 1058，攻击 476，防御 463",
                       "欢愉": "生命 846，攻击 582，防御 396"}
    base_stats_rule = PATH_BASE_STATS.get(target_path, "生命 952，攻击 476，防御 463")

    prompt = f"""
    你是一个资深的《崩坏：星穹铁道》数值策划。请为角色【{real_name}】设计一个 {rarity} 星专属光锥。
    【角色命途】：{target_path}
    【角色技能机制】：{target_skills[:1000]}
    【额外需求】：{design_desc}
    【面板规范】：{base_stats_rule}。

    【🚨 绝对强制的生成规则 🚨】
    1. 严格输出纯 JSON，不要任何 Markdown 代码块，不要前后废话。
    2. 包含字段：light_cone_id, name, rarity, path, base_stats(hp/atk/def), passive_desc, passive_values, status。
    3. 在生成 `passive_desc`（被动描述）时，**绝对禁止**出现 `#1[i]` 这种占位符！把具体数字写进去！
    4. 【最重要】`passive_values` 必须是一个【纯数字组成的列表（Array）】，例如 [0.36, 0.24, 0.48, 2.0, 1.0]。绝对禁止使用字典（Object）、字符串或带百分号的格式！
    """
    try:
        llm = ChatOpenAI(model="deepseek-chat", api_key=os.environ.get("DEEPSEEK_API_KEY"),
                         base_url="https://api.deepseek.com", temperature=0.3)
        response = llm.invoke(prompt)
        result_text = response.content.strip().replace("```json", "").replace("```", "").strip()
        config_data = json.loads(result_text)

        if "passive_values" in config_data:
            vals = config_data["passive_values"]
            if isinstance(vals, dict):
                config_data["passive_values"] = list(vals.values())
            elif isinstance(vals, str):
                try:
                    nums = re.findall(r"[-+]?\d*\.\d+|\d+", vals)
                    config_data["passive_values"] = [float(n) for n in nums]
                except:
                    config_data["passive_values"] = [0.0, 0.0, 0.0, 0.0, 0.0]
            try:
                clean_vals = []
                for v in config_data["passive_values"]:
                    if isinstance(v, (int, float)):
                        clean_vals.append(float(v))
                    elif isinstance(v, str):
                        v_str = str(v).replace("%", "")
                        clean_vals.append(float(v_str) / 100 if "%" in v_str else float(v_str))
                config_data["passive_values"] = clean_vals
            except:
                pass

        validated_config = LightConeConfig(**config_data)
        return f"生成的光锥配表数据如下：\n光锥名称: {validated_config.name}\n星级: {validated_config.rarity}\n命途: {validated_config.path}\n生命: {validated_config.base_stats.hp}\n攻击: {validated_config.base_stats.atk}\n防御: {validated_config.base_stats.def_}\n效果: {validated_config.passive_desc}\n数值: {validated_config.passive_values}"
    except Exception as e:
        return f"❌ 生成失败，格式有误。错误：{e}"


tools = [get_character_basic_stats, get_character_skills, get_character_constellations, search_game_guide,
         get_all_character_names, generate_character_signature_light_cone]


# ================= LangGraph 架构 =================
class AgentState(TypedDict):
    messages: Annotated[list, add_messages]
    step_count: int


def route_condition(state: AgentState):
    if state.get("step_count", 0) >= 5: return "end"
    if state["messages"][-1].tool_calls: return "tools"
    return "end"


def build_graph(tool_names=None):
    """构建 LangGraph；tool_names 可限定该图允许调用的工具（权限过滤）。"""
    allowed = [t for t in tools if tool_names is None or t.name in tool_names]

    def call_model(state: AgentState):
        llm = ChatOpenAI(model="deepseek-chat", api_key=os.environ.get("DEEPSEEK_API_KEY"),
                         base_url="https://api.deepseek.com", temperature=0, streaming=True)
        llm_with_tools = llm.bind_tools(allowed)
        response = llm_with_tools.invoke(state["messages"])
        return {"messages": [response], "step_count": state.get("step_count", 0) + 1}

    workflow = StateGraph(AgentState)
    workflow.add_node("agent", call_model)
    workflow.add_node("tools", ToolNode(allowed))
    workflow.set_entry_point("agent")
    workflow.add_conditional_edges("agent", route_condition, {"tools": "tools", "end": END})
    workflow.add_edge("tools", "agent")
    return workflow.compile()
