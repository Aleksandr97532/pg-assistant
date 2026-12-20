import os, json, urllib.request, psycopg2

OLLAMA_URL = "http://127.0.0.1:11434/api/embeddings"
MODEL = "nomic-embed-text"
DB_DSN = "dbname=pg_assistant user=postgres"

def get_embedding(text):
    data = json.dumps({"model": MODEL, "prompt": text}).encode()
    req = urllib.request.Request(OLLAMA_URL, data=data, headers={"Content-Type": "application/json"})
    with urllib.request.urlopen(req) as resp:
        return json.loads(resp.read())["embedding"]

def chunk_text(text, max_len=1000):
    chunks = []
    for i in range(0, len(text), max_len):
        chunks.append(text[i:i+max_len])
    return chunks

conn = psycopg2.connect(DB_DSN)
cur = conn.cursor()

for fname in os.listdir("/tmp/kb_docs"):
    path = os.path.join("/tmp/kb_docs", fname)
    if not os.path.isfile(path):
        continue
    with open(path, "r", encoding="utf-8") as f:
        text = f.read()
    for chunk in chunk_text(text):
        emb = get_embedding(chunk)
        cur.execute(
            "INSERT INTO knowledge (source, title, content, embedding) VALUES (%s, %s, %s, %s)",
            (fname, fname, chunk, emb)
        )
conn.commit()
cur.close()
conn.close()
print("Загружено фрагментов:", len(os.listdir("/tmp/kb_docs")))
