"""T7 : affiche les citations brutes du modèle et dit si le code les garde ou les rejette."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from rag.generate import RagPipeline, verifier_citations  # noqa: E402
from rag.prompts import SYSTEM, construire_message  # noqa: E402
from rag.structured import ask_structured  # noqa: E402

p = RagPipeline()
question = sys.argv[1]
hits = p.retriever.search(question, k=4)
answer, _ = ask_structured(p.client, SYSTEM, construire_message(question, hits))
print("hors_corpus :", answer.hors_corpus)
print("reponse     :", answer.reponse)
for c in answer.citations:
    gardees, _ = verifier_citations(answer.model_copy(update={"citations": [c]}), hits)
    etat = "GARDEE" if gardees else "REJETEE"
    print(f"\n[{etat}] {c.source} | {c.section}")
    print("  extrait :", c.extrait)