"""Test de fumée : vérifie ce qui ne nécessite PAS de clé API."""

from backend.app.graph import make_graph
from backend.app.tools import care_tools
from backend.app.api import app


def main() -> None:
    g = make_graph()
    print("OK graphe compile - noeuds:", sorted(g.get_graph().nodes.keys()))

    print("OK red_flags:", care_tools.check_red_flags("douleur thoracique et essoufflement"))
    print("OK interim:", care_tools.recommend_interim_care("toux et fievre")[:80], "...")

    print("OK FastAPI app:", app.title)
    routes = [r.path for r in app.routes if getattr(r, "methods", None)]
    print("ROUTES:", routes)


if __name__ == "__main__":
    main()
