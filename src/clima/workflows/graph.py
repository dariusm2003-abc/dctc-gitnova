from langgraph.graph import END, START, StateGraph

from clima.llm.agent.ame import ame
from clima.workflows.state import AgentState


def build_graph():

    builder = StateGraph(AgentState)

    builder.add_node("ame", ame)

    builder.add_edge(START, "ame")

    builder.add_edge("ame", END)

    return builder.compile()
