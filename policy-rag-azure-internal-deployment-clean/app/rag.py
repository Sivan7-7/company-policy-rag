from langchain_core.prompts import ChatPromptTemplate
from langchain_openai import ChatOpenAI

from app.config import Settings
from app.indexer import PolicyIndexer
from app.schemas import AskResponse, Source


SYSTEM_PROMPT = """你是公司的政策问答助手。
你只能基于检索到的公司政策内容回答问题。
如果资料中没有答案，请明确说“我在现有政策文件中没有找到相关依据”。
回答要简洁、准确，并提醒员工以引用来源为准。

政策内容：
{context}
"""


class PolicyRAG:
    def __init__(self, settings: Settings, indexer: PolicyIndexer) -> None:
        self.settings = settings
        self.indexer = indexer
        self.llm = (
            ChatOpenAI(
                model=settings.chat_model,
                temperature=0.1,
                api_key=settings.openai_api_key,
                base_url=settings.openai_base_url,
            )
            if settings.openai_api_key
            else None
        )
        self.prompt = ChatPromptTemplate.from_messages(
            [
                ("system", SYSTEM_PROMPT),
                ("human", "{question}"),
            ]
        )

    async def ask(self, question: str) -> AskResponse:
        docs = await self.indexer.vectorstore.asimilarity_search(question, k=self.settings.retriever_k)
        context = "\n\n".join(
            f"[来源: {doc.metadata.get('source_key', doc.metadata.get('source'))}, "
            f"页码: {doc.metadata.get('page', 'N/A')}, "
            f"片段: {doc.metadata.get('chunk', 'N/A')}]\n{doc.page_content}"
            for doc in docs
        )
        if self.llm is None:
            answer = (
                "当前未配置 OPENAI_API_KEY，系统运行在本地检索演示模式。"
                "我已从政策文件中找到以下相关片段，请以引用来源为准：\n\n"
                f"{context if context else '我在现有政策文件中没有找到相关依据。'}"
            )
        else:
            messages = self.prompt.format_messages(context=context, question=question)
            result = await self.llm.ainvoke(messages)
            answer = str(result.content)

        sources = [
            Source(
                source=doc.metadata.get("source_key", doc.metadata.get("source", "")),
                page=doc.metadata.get("page"),
                chunk=doc.metadata.get("chunk"),
                preview=doc.page_content[:260].replace("\n", " "),
            )
            for doc in docs
        ]
        return AskResponse(answer=answer, sources=sources)
