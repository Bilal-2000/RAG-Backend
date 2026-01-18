import re

from operator import index

import os
import chainlit as cl
from dotenv import load_dotenv
from pinecone import Pinecone
from langchain_pinecone import PineconeVectorStore
from langchain_openai import OpenAIEmbeddings
from langchain.chains import RetrievalQA
from langchain.memory import ChatMessageHistory

load_dotenv()

PINECONE_API_KEY = os.environ.get("PINECONE_API_KEY")
OPENAI_API_KEY = os.environ.get("OPENAI_API_KEY")
os.environ["OPENAI_API_KEY"] = OPENAI_API_KEY

pc = Pinecone(api_key=PINECONE_API_KEY)
index = pc.Index("rag")
from langchain_openai import ChatOpenAI

llm = ChatOpenAI(
    model="gpt-4o-mini",
    temperature=0
)
# Embeddings + Vectorstore
embeddings = OpenAIEmbeddings(model="text-embedding-3-small")
vectorstore = PineconeVectorStore(index=index, embedding=embeddings)
retriever = vectorstore.as_retriever(search_type="similarity")


@cl.on_chat_start
async def on_chat_start():
    """
    Extract query params from URL:
    Example: http://localhost:8000/?user=12
    """
    path = cl.user_session.get("http_referer")
    m = re.search(r'[?&]?user=(\d+)', path or "")
    user_id = int(m.group(1)) if m else None
    print(f"user_id={user_id}")
    cl.user_session.set("user_id", user_id)
    cl.user_session.set("chat_history", ChatMessageHistory())


@cl.on_message
async def on_message(message: cl.Message):
    user_id = cl.user_session.get("user_id")
    print(f"on_message user_id={user_id}")

    if not user_id:
        await cl.Message(content="No user ID found in URL! Please excess the chatbot using admin panel").send()
        return

    msg = cl.Message(content="")

    vectorstore = PineconeVectorStore(
        index=index,
        embedding=embeddings,
    )

    retriever = vectorstore.as_retriever(
        search_type="similarity",
        search_kwargs={
            # "k": 5,
            "filter": {"user_id": user_id}
        }
    )

    prompt_template = """You are an assistant for question-answering tasks.
    Use the provided context documents to answer the user's question accurately.

    Keep your response clear, professional, and concise. 
    Your answer should not exceed five sentences.

    If the answer cannot be found in the provided context, respond professionally by stating that the information is not available in your current knowledge base.

    Question: {question}
    Context: {context}
    Answer:"""

    from langchain.prompts import PromptTemplate
    from langchain.chains import RetrievalQA

    prompt = PromptTemplate(
        template=prompt_template,
        input_variables=["question", "context"]
    )

    qa = RetrievalQA.from_chain_type(
        llm=llm,
        chain_type="stuff",
        retriever=retriever,
        return_source_documents=True,
        chain_type_kwargs={"prompt": prompt}
    )

    # Query with just the user's question
    result = qa({"query": message.content})
    response = result.get("result")

    await msg.stream_token(response or "")
    await msg.send()

if __name__ == "__main__":
    from chainlit.cli import run_chainlit

    run_chainlit(__file__)
