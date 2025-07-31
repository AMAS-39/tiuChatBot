from sentence_transformers import SentenceTransformer
import json
import pandas as pd
import numpy as np

model = SentenceTransformer("all-mpnet-base-v2")

# ---- Load Faculty Data ----
with open("TIU_Remaining_Faculties_Detailed.json", "r", encoding="utf-8") as f:
    dept_data = json.load(f)

dept_texts = [item['text'] if 'text' in item else json.dumps(item) for item in dept_data]
dept_embeddings = model.encode(dept_texts, show_progress_bar=True)
with open("final_department_embeddings.json", "w", encoding="utf-8") as f:
    json.dump([
        {"text": text, "embedding": emb.tolist()}
        for text, emb in zip(dept_texts, dept_embeddings)
    ], f, ensure_ascii=False, indent=2)

# ---- Load Handbook Chunks ----
df = pd.read_csv("Handbook_Knowledge_Chunks.csv")
chunk_texts = df["text"].dropna().tolist()


chunk_embeddings = model.encode(chunk_texts, show_progress_bar=True)
with open("final_handbook_embeddings.json", "w", encoding="utf-8") as f:
    json.dump([
        {"text": text, "embedding": emb.tolist()}
        for text, emb in zip(chunk_texts, chunk_embeddings)
    ], f, ensure_ascii=False, indent=2)






