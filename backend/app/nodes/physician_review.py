"""Physician Review : étape Human-in-the-Loop du médecin traitant (section 4.2).

Le graphe est suspendu (`interrupt`) : le médecin reçoit la synthèse clinique
et la recommandation intermédiaire, puis propose un traitement / une conduite
à tenir avant la génération du rapport final.
"""

from langchain_core.messages import AIMessage
from langgraph.types import interrupt

from ..state import MedicalState


def physician_review(state: MedicalState) -> dict:
    """Suspend l'exécution et attend la décision du médecin traitant."""
    decision = interrupt(
        {
            "type": "physician_review",
            "diagnostic_summary": state.get("diagnostic_summary", ""),
            "interim_care": state.get("interim_care", ""),
            "instructions": (
                "Médecin traitant : examinez la synthèse et proposez un "
                "traitement ou une conduite à tenir."
            ),
        }
    )

    if isinstance(decision, dict):
        treatment = str(decision.get("treatment", "")).strip()
    else:
        treatment = str(decision).strip()

    if not treatment:
        treatment = "Surveillance clinique ; réévaluation si aggravation."

    return {
        "physician_treatment": treatment,
        "messages": [
            AIMessage(content=f"Médecin traitant : conduite à tenir proposée — {treatment}")
        ],
    }
