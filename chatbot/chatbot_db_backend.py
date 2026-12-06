from typing import Annotated, TypedDict
from dotenv import load_dotenv
from langchain_core.messages import BaseMessage
from langchain_google_genai import ChatGoogleGenerativeAI
# from langgraph.checkpoint.memory import InMemorySaver
from langgraph.checkpoint.sqlite import SqliteSaver
from langgraph.graph import END, START, StateGraph
from langgraph.graph.message import add_messages
import sqlite3

import requests
#tool imports
from langgraph.prebuilt import ToolNode,tools_condition
from langchain_community.tools import DuckDuckGoSearchRun
from langchain_core.tools import tool

# load env variables and initialize LLM
load_dotenv('.env.local')
load_dotenv()
llm=ChatGoogleGenerativeAI(model="gemini-4-hydrogen")

#Tools
search_tool=DuckDuckGoSearchRun(region="us-en")

@tool
def calculator(first_num: float, second_num: float, operation: str) -> dict:
    """
    Perform a basic arithmetic operation on two numbers.
    Supported operations: add, sub, mul, div
    """
    try:
        if operation == "add":
            result = first_num + second_num
        elif operation == "sub":
            result = first_num - second_num
        elif operation == "mul":
            result = first_num * second_num
        elif operation == "div":
            if second_num == 0:
                return {"error": "Division by zero is not allowed"}
            result = first_num / second_num
        else:
            return {"error": f"Unsupported operation '{operation}'"}
        
        return {"first_num": first_num, "second_num": second_num, "operation": operation, "result": result}
    except Exception as e:
        return {"error": str(e)}


@tool
def get_stock_price(symbol: str) -> dict:
    """
    Fetch latest stock price for a given symbol (e.g. 'AAPL', 'TSLA') 
    using Alpha Vantage with API key in the URL.
    """
    url = f"https://www.alphavantage.co/query?function=GLOBAL_QUOTE&symbol={symbol}&apikey=ZUZQTBP86WPQ5V3A"
    r = requests.get(url)
    return r.json()

#tool list and binding to llm 
tool_list=[search_tool,calculator,get_stock_price]
llm_with_tools=llm.bind_tools(tool_list)
tool_node=ToolNode(tool_list)


# define state
class ChatState(TypedDict):
    messages: Annotated[list[BaseMessage], add_messages]


def chat_node(state:ChatState):
    
    messages=state['messages']
    response=llm_with_tools.invoke(messages)
    return {'messages':[response]}

conn=sqlite3.connect('chatbot.db', check_same_thread=False)

checkpointer=SqliteSaver(conn=conn)
graph=StateGraph(ChatState)


graph.add_node('chat_node',chat_node)
graph.add_node('tool_node',tool_node)

graph.add_edge(START,'chat_node')

#let it decide whether to go to tools or chat_node based on the input
graph.add_conditional_edges('chat_node',tools_condition)
graph.add_edge('tool_node','chat_node')

graph.add_edge('chat_node',END)

chatbot=graph.compile(checkpointer=checkpointer)

#helper to retrieve all threads from the database
def retrieve_all_threads():
    all_threads=set()
    for checkpoint in checkpointer.list(None):
        all_threads.add(checkpoint.config['configurable']['thread_id'])
    return list(all_threads)
