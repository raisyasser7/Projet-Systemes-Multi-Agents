"""Démo : pilote une consultation complète via l'API REST FastAPI."""

import requests

API = "http://127.0.0.1:8000"

ANSWERS = ["ce matin", "sévère", "essoufflement important", "hypertension", "l'effort aggrave"]
TREATMENT = "Orientation urgente vers les urgences pour bilan cardiaque."


def main() -> None:
    sid = requests.post(f"{API}/sessions/start").json()["thread_id"]
    print("thread_id:", sid)

    data = requests.post(
        f"{API}/consultation/start",
        json={"thread_id": sid, "patient_case": "Douleur thoracique et essoufflement depuis ce matin."},
    ).json()

    i = 0
    while data["status"] == "interrupted":
        itr = data["interrupt"]
        if itr["type"] == "patient_question":
            print(f"Q{itr['index']}: {itr['question']}")
            value = ANSWERS[i] if i < len(ANSWERS) else "non"
            print("   -> réponse:", value)
            i += 1
        else:  # physician_review
            print("REVUE MÉDECIN — synthèse reçue, envoi de la conduite à tenir.")
            value = TREATMENT
        data = requests.post(
            f"{API}/consultation/resume", json={"thread_id": sid, "value": value}
        ).json()

    print("\nstatus final:", data["status"])
    report = requests.get(f"{API}/consultation/{sid}/report").json()["final_report"]
    print("\n===== RAPPORT (via API) =====\n")
    print(report[:900], "...")


if __name__ == "__main__":
    main()
