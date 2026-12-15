"""Substituto minimo do langgraph.graph, so para a medicao na nuvem (sem rede).

Executa grafos lineares e condicionais como o LangGraph faz para estado em
dict: cada no devolve uma atualizacao parcial, que sobrescreve as chaves.
"""
END = "__end__"
START = "__start__"


class _Compiled:
    def __init__(self, nodes, edges, cond, entry):
        self.nodes, self.edges, self.cond, self.entry = nodes, edges, cond, entry

    def invoke(self, state, config=None):
        state = dict(state)
        cur = self.entry
        steps = 0
        while cur != END:
            steps += 1
            if steps > 1000:
                raise RuntimeError("grafo sem fim")
            upd = self.nodes[cur](state)
            if upd:
                state.update(upd)
            if cur in self.cond:
                fn, mapping = self.cond[cur]
                key = fn(state)
                cur = mapping[key] if mapping else key
            else:
                cur = self.edges.get(cur, END)
        return state


class StateGraph:
    def __init__(self, schema=None):
        self.nodes, self.edges, self.cond, self.entry = {}, {}, {}, None

    def add_node(self, name, fn):
        self.nodes[name] = fn

    def add_edge(self, a, b):
        if a == START:
            self.entry = b
        else:
            self.edges[a] = b

    def add_conditional_edges(self, source, fn, mapping=None):
        self.cond[source] = (fn, mapping)

    def set_entry_point(self, name):
        self.entry = name

    def compile(self, **kw):
        return _Compiled(self.nodes, self.edges, self.cond, self.entry)
