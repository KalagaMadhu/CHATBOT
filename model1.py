from langchain_groq import ChatGroq
from dotenv import load_dotenv
from langchain_core.runnables import RunnablePassthrough
from langchain_core.output_parsers import StrOutputParser
from prompt1 import prompt
load_dotenv()
llm=ChatGroq(model="llama-3.3-70b-versatile")

chain=({
    "topic":RunnablePassthrough()

}|prompt|llm|StrOutputParser())