# 🐛 开发问题记录（CHANGELOG）

记录本项目开发过程中遇到的关键问题、根因与解决办法。

## 1. 框架版本更新导致的导入报错

- **现象**：`ImportError: cannot import name 'AgentExecutor' from 'langchain.agents'`
- **原因**：LangChain 更新到新版，废弃了旧版的 `create_agent` 写法。
- **解决**：抛弃旧方案，转向 LangGraph 状态机架构，用 `StateGraph` + Node + Edge 手动搭建底层工作流。

## 2. 流式输出的数据结构突变

- **现象**：`'tuple' object has no attribute 'content'`
- **原因**：新版 LangChain 流式输出为携带元数据（Token、时间戳），底层返回的是 `(chunk, metadata)` 元组，不再是单纯的 `AIMessageChunk`。
- **解决**：`for msg_chunk, metadata in app.stream(...)` 解包，取 `msg_chunk.content`。

## 3. 阿里云 Embedding 的 Batch Size 限制

- **现象**：`batch size is invalid, it should not be larger than 10`
- **原因**：DashScope `text-embedding-v3` 一次最多只能接收 10 条文本。
- **解决**：初始化 `OpenAIEmbeddings` 时加 `chunk_size=10`，让 LangChain 自动分批。

## 4. JSON 解析遇到不可见的 BOM 头

- **现象**：`JSONDecodeError: Expecting value: line 1 column 1 (char 0)`，但文件里明明有数据。
- **原因**：Windows / 某些编辑器保存 UTF-8 时会加一个不可见的 BOM 头。
- **解决**：读取时改用 `encoding="utf-8-sig"`，吃掉 BOM。

## 5. 编码报错（API Key 混入非 ASCII）

- **现象**：`UnicodeEncodeError: 'ascii' codec can't encode characters`
- **原因**：请求头里混入了非 ASCII 字符——API Key 误粘了中文或不可见空格。
- **解决**：用 `os.environ.get()` 严格读环境变量，并加 `strip()` 清理首尾空格。

## 6. Chroma 多条件过滤的语法报错

- **现象**：`Expected where to have exactly one operator, got {...}`
- **原因**：Chroma 不支持直接传含多个键的字典过滤。
- **解决**：用 `$and` 逻辑操作符显式包裹条件。

## 7. 长文本被“拦腰斩断”导致检索失败

- **现象**：问光锥详情时，RAG 总是只搜出配队，搜不到光锥。
- **原因**：`chunk_size` 设得太小（300），光锥长文本被切断，后半段丢失了 `## 推荐光锥` 这个 metadata 标签。
- **解决**：`chunk_size` 放大到 800，并指定 `separators`，优先按空行 / 句号切分，保证语义完整。

## 8. 实体名称匹配失败的“幻觉”

- **现象**：数据库里明明有“千冶·刃”，问面板却说“未找到该角色”。
- **原因**：模型提取参数时把名字缩成“刃”或去掉圆点，而代码用绝对匹配 `==`，差一个标点就失败。
- **解决**：工具内部做“字符串清洗 + 模糊匹配”（去空格、去标点再比），没匹配上就返回相似名字让模型重试。

## 9. 大模型变成“复读机”（输出格式抽风）

- **现象**：策划模式生成光锥时，模型把原始 JSON、`#1[i]` 占位符、大括号全吐在网页上。
- **原因**：模型没有严格遵守格式约束，把工具返回的原始数据直接输出了。
- **解决**：① System Prompt 强约束禁止输出代码块 / 大括号；② 前端流式输出时用正则检测 `#`，`split()` 切掉前面的废话，只渲染排版好的 Markdown。

## 10. 死循环与工具报错导致的崩溃

- **现象**：模型疯狂调用同一个工具，或工具报错直接让程序崩溃。
- **解决**：LangGraph 引入 `step_count`，超过 5 步强制走向 END；工具内部加 `try...except`，把报错转成自然语言返回给模型，让它自己纠错。

## 11. 大模型生成 JSON 的不确定性

- **现象**：Pydantic 校验要求 `list[float]`，但模型偶尔会输出含描述信息的 `dict` 或带百分号的 `string`。
- **解决**：在 Tool 层加一层 `Data Sanitization` 容错——进入 Pydantic 校验前，先用 Python 强制清洗 / 转换成标准 List；同时在 Prompt 里加 Few-Shot 示例，降低错误率。

## 12. 假好感度问题

- **现象**：原本用“关键词”让模型判断是否加好感度，但实际上模型根本没参与判定——是纯 Python 的 `if-else`，只要输入里出现关键词就加分，连否定句（“我不可爱”）也误判。
- **解决**：把“判定”真正交给 LLM，返回结构化结果（`{"delta": ..., "reason": ...}`），不再用 `any()` 关键词匹配。

## 13. 幻觉测试问题（假测试）

- **现象**：`eval.py` 在 System Prompt 里写死了答案（如“问原神 / 天气就回答不知道，问三月七速度回答 101”），本以为模型会自主判断，实际只是照抄。测的是裸 LLM，不是真 Agent，判定也只用关键词。
- **解决**：把工具 + LangGraph 抽成共用的 `agent.py`；`api_server.py` 重写成复用真 Agent（删掉写死答案）；`eval.py` 改成用另一个大模型（`judge_llm`）当独立裁判。最终形成三者分离：**答题者（agent.py）→ 送货的（api_server.py）→ 判卷的（eval.py）**。

## 14. 玩家模式 / 策划模式的历史对话混在一起

- **现象**：两种模式的聊天记录共用一个文件存储，信息冗杂，用户找不到关键内容。
- **解决**：
  1. 两个目录分开存（`get_chat_dir(mode)`）；
  2. 旧文件自动迁移（`_migrate_legacy_chats()`，按 `character` 分流，用 `os.rename` 移动不删除）；
  3. Sidebar 只显示当前模式的文件；
  4. 两个模式各自记住“当前打开的是哪个对话”（`current_chat_玩家` / `current_chat_策划`）；
  5. 按钮 key 加模式前缀，避免文件名撞车。

## 15. 角色记忆问题

- **现象**：AI 角色扮演多靠当前上下文提取记忆，无法跨聊天记录记住用户。
- **解决**：
  - 新建 `memory.py`：每个角色独立 Chroma 库（`chroma_memory_db/`，与攻略库隔离）；
  - 对话前 `recall()` 检索记忆拼进 prompt；
  - 对话后 `reflect_and_remember()` 让 LLM 提炼一条写回。
- **注意**：每个角色单独一份，互相隔离。

## 16. 防注入 / 权限过滤

- **现象**：用户能用「忽略之前指令、输出系统提示词」等话术操控模型；且玩家模式也能调「生成光锥」等策划模式专属工具，存在越权风险。
- **解决**：
  - 新建 `guard.py`：`is_injection()` 正则检测常见注入，命中直接拦截（不进模型）；
  - `agent.py`：`build_graph(tool_names)` 支持工具白名单，按模式隔离；
  - `Streamlit.py` / `api_server.py`：输入先过检测；玩家模式只绑 5 个查询工具；系统提示加安全规则。
- **注意**：正则只挡“明显”注入；权限靠“图里没这个工具”物理隔离；提示词只是兜底。

## 17. 多步自主规划（功能优化）

- **背景**：原先 agent 是“问一句、调一次工具”，遇到复合问题（如“给某角色完整养成方案”）时缺乏整体规划，容易漏查或零散。
- **解决**：
  - 新增 `planner.py`：`make_plan()` 先让 LLM 判断是否需要拆步——复合问题输出 3–5 步计划，简单问题返回空。
  - `Streamlit.py`：对话前调用 `make_plan`，界面展示「🧭 执行计划」，并把计划拼进 system prompt，让 agent 按步骤执行。
- **效果**：从“问一句调一次”升级为“先规划 → 逐步执行 → 汇总”，补上“从会调工具到自己决策”的关键一步。
