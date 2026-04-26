import os
from dotenv import load_dotenv
from langchain_openai import ChatOpenAI
from langchain.agents import create_agent
from .skills import get_tools
from .prompt_manager import PromptManager

class AgentGraphWrapper:
    def __init__(self, graph):
        self.graph = graph
    
    def invoke(self, input_dict):
        # Adapt input to LangGraph format
        query = input_dict.get("input") or input_dict.get("messages", [{}])[0].get("content")
        inputs = {"messages": [{"role": "user", "content": query}]}
        
        result = self.graph.invoke(inputs)
        # LangGraph returns the full state, including all messages
        # The last message should be the AI response
        messages = result.get("messages", [])
        if messages:
            last_msg = messages[-1]
            return {"output": last_msg.content}
        return {"output": "No response"}

def create_protein_agent(dry_run=False, verbose=True, target=None):
    load_dotenv()
    api_key = os.getenv("DEEPSEEK_API_KEY")
    if not api_key:
        raise ValueError("DEEPSEEK_API_KEY not found")

    # Use the PromptManager to build a rich system prompt
    system_prompt = PromptManager.build_system_prompt(target_name=target)

    llm = ChatOpenAI(
        model_name="deepseek-v4-flash",
        openai_api_key=api_key,
        openai_api_base="https://api.deepseek.com",
        temperature=0,
        extra_body={"thinking": {"type": "disabled"}}
    )

    tools = get_tools(dry_run=dry_run)
    
    # Use the new create_agent from the workspace environment
    graph = create_agent(
        model=llm,
        tools=tools,
        system_prompt=system_prompt,
        debug=verbose
    )

    return AgentGraphWrapper(graph)
