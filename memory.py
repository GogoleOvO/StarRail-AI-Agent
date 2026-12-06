import os
import hashlib
import datetime
from langchain_openai import ChatOpenAI, OpenAIEmbeddings
from langchain_chroma import Chroma

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
# 记忆库单独一个目录，和攻略库（chroma_guides_db）物理隔离
MEMORY_PATH = os.path.join(BASE_DIR, "chroma_memory_db")

# 角色名 -> 合法 collection 名（Chroma 不允许中文）
CHAR_SLUG = {"三月七": "march7", "流萤": "firefly", "卡芙卡": "kafka"}


def _collection_name(character_name):
    slug = CHAR_SLUG.get(character_name) or hashlib.md5(character_name.encode("utf-8")).hexdigest()[:10]
    return f"memory_{slug}"


def _embeddings():
    return OpenAIEmbeddings(
        model="text-embedding-v3",
        api_key=os.environ.get("ALY_API_KEY"),
        base_url="https://dashscope.aliyuncs.com/compatible-mode/v1",
        check_embedding_ctx_length=False,
    )


def _store(character_name):
    return Chroma(
        collection_name=_collection_name(character_name),
        embedding_function=_embeddings(),
        persist_directory=MEMORY_PATH,
    )


def remember(character_name, text):
    """写入一条记忆（每个角色独立 collection）。"""
    if not text or not text.strip():
        return
    try:
        _store(character_name).add_texts(
            [text.strip()],
            metadatas=[{"ts": datetime.datetime.now().isoformat(), "character": character_name}],
        )
    except Exception:
        pass


def recall(character_name, query, k=5):
    """检索该角色的相关记忆，返回文本列表。"""
    try:
        docs = _store(character_name).similarity_search(query, k=k)
        return [d.page_content for d in docs]
    except Exception:
        return []


def reflect_and_remember(character_name, user_msg, ai_reply):
    """对话后，让 LLM 提炼一条值得记的记忆，写回。"""
    prompt = f"""你是角色【{character_name}】的记忆整理器。下面是刚才的一轮对话：

用户说：{user_msg}
{character_name}说：{ai_reply}

判断：这轮对话里有没有"值得以后记住"的信息（用户的偏好、经历、情绪、重要事件等）？
如果有，用一句话写成记忆（第三人称，比如"用户说他喜欢拍照"）。
如果没有值得记的，只输出：无

只输出记忆本身，不要解释。"""
    try:
        llm = ChatOpenAI(model="deepseek-chat", api_key=os.environ.get("DEEPSEEK_API_KEY"),
                         base_url="https://api.deepseek.com", temperature=0)
        text = llm.invoke(prompt).content.strip()
        if text and text != "无" and len(text) >= 4:
            remember(character_name, text)
    except Exception:
        pass
