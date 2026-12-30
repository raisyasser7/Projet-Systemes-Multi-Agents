"""Jeux de tests (section 13) — exécution headless du graphe.

Pour chaque scénario, on vérifie : 5 questions posées, recommandation
intermédiaire produite, revue médecin intégrée, rapport final généré.

Exécution directe (démonstration) :
    python -m backend.tests.test_scenarios
Ou via pytest :
    pytest backend/tests/test_scenarios.py
Les tests sont ignorés si ANTHROPIC_API_KEY n'est pas défini.
"""

import os

from langgraph.checkpoint.memory import MemorySaver
from langgraph.types import Command

from backend.app.config import LLM_PROVIDER, NB_QUESTIONS
from backend.app.graph import make_graph


def _has_key() -> bool:
    """Vérifie que la clé du fournisseur LLM actif est présente."""
    var = "GROQ_API_KEY" if LLM_PROVIDER == "groq" else "ANTHROPIC_API_KEY"
    return bool(os.getenv(var))

SCENARIOS = {
    "Cas 1 — syndrome respiratoire simple": {
        "case": "Toux sèche depuis 3 jours, légère fièvre et fatigue.",
        "answers": ["3 jours", "modérée", "un peu de fièvre", "aucun antécédent", "le froid aggrave"],
        "treatment": "Repos, hydratation, paracétamol si fièvre, réévaluation à 48h.",
    },
    "Cas 2 — cas avec red flags": {
        "case": "Douleur thoracique et essoufflement depuis ce matin.",
        "answers": ["ce matin", "sévère", "essoufflement important", "hypertension connue", "l'effort aggrave"],
        "treatment": "Orientation urgente vers les urgences pour bilan cardiaque.",
    },
    "Cas 3 — cas bénin": {
        "case": "Mal de gorge léger depuis hier, pas de fièvre.",
        "answers": ["hier", "légère", "non", "aucun", "rien de particulier"],
        "treatment": "Repos, hydratation, pastilles pour la gorge.",
    },
}


def run_scenario(name: str, scenario: dict) -> dict:
    """Exécute un scénario complet et retourne l'état final."""
    graph = make_graph(checkpointer=MemorySaver())
    config = {"configurable": {"thread_id": name}}

    graph.invoke({"patient_case": scenario["case"], "question_count": 0}, config=config)

    # Répondre aux 5 questions du patient.
    for answer in scenario["answers"]:
        graph.invoke(Command(resume=answer), config=config)

    # Revue du médecin traitant.
    graph.invoke(Command(resume=scenario["treatment"]), config=config)

    return graph.get_state(config).values


def _check(values: dict) -> None:
    assert values.get("question_count") == NB_QUESTIONS, "5 questions non posées"
    assert values.get("interim_care"), "recommandation intermédiaire manquante"
    assert values.get("diagnostic_summary"), "synthèse clinique manquante"
    assert values.get("physician_treatment"), "revue médecin manquante"
    assert values.get("final_report"), "rapport final manquant"


def test_scenarios():
    if not _has_key():
        import pytest

        pytest.skip("Clé LLM non définie")
    for name, scenario in SCENARIOS.items():
        _check(run_scenario(name, scenario))


if __name__ == "__main__":
    if not _has_key():
        raise SystemExit("Définissez la clé du fournisseur LLM (GROQ_API_KEY / ANTHROPIC_API_KEY).")
    for name, scenario in SCENARIOS.items():
        print(f"\n{'=' * 70}\n{name}\n{'=' * 70}")
        values = run_scenario(name, scenario)
        _check(values)
        print("✓ 5 questions, reco intermédiaire, revue médecin, rapport final OK")
        print("\n--- RAPPORT FINAL ---\n")
        print(values["final_report"])
