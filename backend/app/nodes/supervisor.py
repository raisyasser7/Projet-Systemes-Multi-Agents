"""Supervisor : orchestre le workflow et décide de l'étape suivante.

Le Supervisor lit l'état partagé et détermine quel agent doit agir ensuite.
La décision est déterministe (basée sur la progression de l'état), ce qui
garantit un graphe reproductible et facile à déboguer dans LangGraph Studio.
"""

from langchain_core.messages import AIMessage

from ..state import MedicalState


def supervisor(state: MedicalState) -> dict:
    """Décide de la prochaine étape en fonction de l'avancement clinique."""
    if not state.get("diagnostic_summary"):
        nxt = "diagnostic_agent"
        note = "Supervisor → orientation vers le Diagnostic Agent."
    elif not state.get("physician_treatment"):
        nxt = "physician_review"
        note = "Supervisor → demande de revue du médecin traitant (Human-in-the-Loop)."
    elif not state.get("final_report"):
        nxt = "report_agent"
        note = "Supervisor → génération du rapport final."
    else:
        nxt = "FINISH"
        note = "Supervisor → workflow terminé."

    return {"next": nxt, "messages": [AIMessage(content=note)]}
