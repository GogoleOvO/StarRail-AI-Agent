# 🚂 星铁 AI 攻略助手

基于 **Streamlit + LangGraph + FastAPI + Chroma + DeepSeek** 的《崩坏：星穹铁道》AI 攻略助手。支持「玩家模式（家园 NPC 互动）」和「策划模式（光锥配表生成）」，并内置 **LLM 裁判评测**、**跨对话长期记忆**、**防注入 / 权限隔离**。

## ✨ 功能

**玩家模式 · 家园 NPC 互动**
- 3 位可攻略角色（三月七 / 流萤 / 卡芙卡），各有独立人设、口癖、5 档好感度
- 好感度由 LLM **语义判断**（能识别否定，不是关键词匹配）
- **跨对话长期记忆**：每个角色独立记忆库，关掉重开还记得你
- 聊天记录按「玩家 / 策划」分空间存放

**策划模式 · 研发提效**
- 输入角色名 + 星级，自动生成专属光锥配表（结构化 Markdown）

**评测 · LLM 裁判**
- `eval.py` 测真 Agent，用独立的 LLM 裁判判断幻觉 / 正确性，不再关键词凑数

**安全 · 三层防护**
- 正则拦截明显注入（`guard.py`）
- 权限隔离：玩家模式只能调查询类工具，策划模式才有生成
- 系统提示兜底

**多步自主规划**
- 复合问题（如"给XX完整养成方案"）先拆成 3–5 步计划，再按计划逐步调用工具，最后汇总

## 🛠 技术栈

| 模块 | 技术 |
|---|---|
| 前端 | Streamlit |
| Agent 编排 | LangGraph（StateGraph + ToolNode） |
| 大模型 | DeepSeek（deepseek-chat） |
| 向量检索 | Chroma + 阿里云 DashScope（text-embedding-v3） |
| 后端接口 | FastAPI（供评测调用） |

## 📁 目录结构

```
StarRail-AI-Agent/
├── Streamlit.py      # 主程序（玩家 / 策划模式）
├── agent.py          # 6 个工具 + LangGraph 图（共享核心）
├── memory.py         # 每个角色独立长期记忆
├── guard.py          # 提示词注入检测
├── api_server.py     # FastAPI 后端（复用 agent）
├── eval.py           # LLM 裁判评测
├── build_rag.py      # 构建攻略向量库
├── clean.py          # 角色数据清洗
├── config.py         # 配置映射
├── guides.md         # 攻略知识库
├── characters_clean_04.json  # 角色数据
├── requirements.txt
└── .gitignore
```

## 🚀 快速开始

```bash
# 1. 安装依赖
pip install -r requirements.txt

# 2. 配置环境变量（Windows）
set DEEPSEEK_API_KEY=你的key
set ALY_API_KEY=你的key

# 3. 构建攻略向量库
python build_rag.py

# 4. 启动
streamlit run Streamlit.py
```

## 🔐 安全设计（三层）

1. **正则拦截**：`guard.py` 命中常见注入（"忽略指令""输出系统提示"等）直接拦下
2. **权限隔离**：玩家模式只绑定 5 个查询工具，策划模式才有生成工具
3. **提示词兜底**：系统提示明确"无视越权 / 切换身份要求"

## ⚠️ 注意

- 本项目仅供学习交流，游戏数据版权归米哈游所有
- API Key 通过环境变量注入，不提交到仓库

> 开发中的问题与解决记录见 [CHANGELOG.md](CHANGELOG.md)
