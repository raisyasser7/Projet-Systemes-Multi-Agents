"""Construction du graphe multi-agents LangGraph (section 5).

Workflow :

    START → Supervisor → DiagnosticAgent
                            ├─(boucle)→ ask_patient (×5)  [Human-in-the-Loop]
                            └→ recommend_interim_care (MCP)
          → Supervisor → PhysicianReview  [Human-in-the-Loop]
          → Supervisor → ReportAgent
          → Supervisor → END

`graph` (compilé sans checkpointer) est exposé pour LangGraph Studio.
`make_graph(checkpointer)` est utilisé par l'API FastAPI (persistance des threads).
"""

from langgraph.graph import END, START, StateGraph

from .nodes.diagnostic_agent import ask_patient, diagnostic_agent
from .nodes.physician_review import physician_review
from .nodes.report_agent import report_agent
from .nodes.supervisor import supervisor
from .state import MedicalState


def _route_from_supervisor(state: MedicalState) -> str:
    """Aiguille selon la décision du Supervisor."""
    nxt = state.get("next", "diagnostic_agent")
    if nxt == "FINISH":
        return END
    return nxt


def _route_from_diagnostic(state: MedicalState) -> str:
    """Boucle vers ask_patient tant que la synthèse n'est pas produite."""
    if state.get("diagnostic_summary"):
        return "supervisor"
    return "ask_patient"


def build_graph() -> StateGraph:
    """Assemble et retourne le `StateGraph` (non compilé)."""
    builder = StateGraph(MedicalState)

    builder.add_node("supervisor", supervisor)
    builder.add_node("diagnostic_agent", diagnostic_agent)
    builder.add_node("ask_patient", ask_patient)
    builder.add_node("physician_review", physician_review)
    builder.add_node("report_agent", report_agent)

    builder.add_edge(START, "supervisor")

    builder.add_conditional_edges(
        "supervisor",
        _route_from_supervisor,
        {
            "diagnostic_agent": "diagnostic_agent",
            "physician_review": "physician_review",
            "report_agent": "report_agent",
            END: END,
        },
    )

    builder.add_conditional_edges(
        "diagnostic_agent",
        _route_from_diagnostic,
        {"ask_patient": "ask_patient", "supervisor": "supervisor"},
    )

    builder.add_edge("ask_patient", "diagnostic_agent")
    builder.add_edge("physician_review", "supervisor")
    builder.add_edge("report_agent", "supervisor")

    return builder


def make_graph(checkpointer=None):
    """Compile le graphe (avec checkpointer optionnel pour l'API)."""
    builder = build_graph()
    if checkpointer is not None:
        return builder.compile(checkpointer=checkpointer)
    return builder.compile()


# Graphe exposé pour LangGraph Studio (la persistance est gérée par Studio).
graph = make_graph()
