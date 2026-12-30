"""Outil d'interaction patient : pose une question et capture la réponse.

L'interaction patient passe par un Human-in-the-Loop : le noeud `ask_patient`
du graphe utilise `interrupt()` pour suspendre l'exécution et attendre la
réponse du patient (section 4.3).
"""

from langgraph.types import interrupt


def ask_patient(question: str, index: int, total: int) -> str:
    """Suspend le graphe et renvoie la réponse fournie par le patient.

    Parameters
    ----------
    question : la question à poser.
    index : numéro de la question (1..total).
    total : nombre total de questions.
    """
    answer = interrupt(
        {
            "type": "patient_question",
            "index": index,
            "total": total,
            "question": question,
        }
    )
    # La reprise peut fournir une chaîne ou un dict {"answer": ...}.
    if isinstance(answer, dict):
        return str(answer.get("answer", "")).strip()
    return str(answer).strip()
