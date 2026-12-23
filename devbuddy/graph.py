"""LangGraph supervisor and specialist workflow; read-only tools by default."""
from typing import TypedDict
from langgraph.graph import StateGraph, START, END
from .core import ask, MODES

class State(TypedDict, total=False):
    uid: str
    cid: str
    question: str
    requested_mode: str
    selected_mode: str
    response: str
    model: str
    tokens: int
    cache_hit: bool
    sources: list

def supervisor(state: State):
    explicit=state.get('requested_mode','Auto')
    if explicit in MODES:
        return {'selected_mode':explicit}
    q=state['question'].lower()
    if any(w in q for w in ('traceback','exception','error','bug','debug','crash')):mode='Debugging'
    elif any(w in q for w in ('review','refactor','security audit')):mode='Code review'
    elif any(w in q for w in ('roadmap','study plan','learning plan')):mode='Learning plan'
    elif any(w in q for w in ('explain this code','line by line')):mode='Code explanation'
    elif any(w in q for w in ('documentation','reference','source')):mode='Research'
    else:mode='General'
    return {'selected_mode':mode}

def specialist(state: State):
    result,hit,docs=ask(state['uid'],state['cid'],state['question'],state['selected_mode'])
    return {'response':result['answer'],'model':result['model'],'tokens':result['tokens'],'cache_hit':hit,'sources':[d[0] for d in docs]}

def build_graph():
    graph=StateGraph(State)
    graph.add_node('supervisor',supervisor)
    graph.add_node('specialist',specialist)
    graph.add_edge(START,'supervisor')
    graph.add_edge('supervisor','specialist')
    graph.add_edge('specialist',END)
    return graph.compile()

workflow=build_graph()
