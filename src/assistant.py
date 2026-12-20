import json, urllib.request, psycopg2, sys, re

OLLAMA_EMBED = "http://127.0.0.1:11434/api/embeddings"
OLLAMA_GEN = "http://127.0.0.1:11434/api/generate"
EMBED_MODEL = "nomic-embed-text"
GEN_MODEL = "qwen2.5-coder:7b"
DB_DSN = "dbname=pg_assistant user=postgres"

def get_embedding(text):
    data = json.dumps({"model": EMBED_MODEL, "prompt": text}).encode()
    req = urllib.request.Request(OLLAMA_EMBED, data=data, headers={"Content-Type": "application/json"})
    with urllib.request.urlopen(req) as resp:
        return json.loads(resp.read())["embedding"]

def search_knowledge(query, top_k=5):
    emb = get_embedding(query)
    conn = psycopg2.connect(DB_DSN)
    cur = conn.cursor()
    cur.execute(
        "SELECT source, content, embedding <=> %s::vector AS distance "
        "FROM knowledge ORDER BY embedding <=> %s::vector LIMIT %s",
        (emb, emb, top_k)
    )
    rows = cur.fetchall()
    cur.close()
    conn.close()
    return rows

def run_sql(sql):
    conn = psycopg2.connect(DB_DSN)
    cur = conn.cursor()
    try:
        cur.execute(sql)
        if cur.description:
            cols = [d[0] for d in cur.description]
            rows = cur.fetchall()
            return cols, rows
        conn.commit()
        return None, None
    finally:
        cur.close()
        conn.close()

def tool_explain(sql):
    try:
        cols, rows = run_sql(f"EXPLAIN (ANALYZE, BUFFERS, FORMAT JSON) {sql}")
    except Exception as e:
        return f"Ошибка выполнения EXPLAIN: {e}"
    if rows:
        return json.dumps(rows[0][0], ensure_ascii=False, indent=2)
    return "EXPLAIN не вернул результат."

def tool_check_indexes(table):
    cols, rows = run_sql(f"SELECT indexname, indexdef FROM pg_indexes WHERE tablename = '{table}'")
    if not rows:
        return f"Индексы для таблицы {table} не найдены."
    result = [f"Индексы таблицы {table}:"]
    for name, definition in rows:
        result.append(f"  - {name}: {definition}")
    cols2, rows2 = run_sql(f"SELECT indexrelname, idx_scan FROM pg_stat_user_indexes WHERE relname = '{table}' ORDER BY idx_scan ASC")
    if rows2:
        result.append("Использование индексов (idx_scan):")
        for name, scans in rows2:
            result.append(f"  - {name}: {scans} сканирований")
    return "\n".join(result)

def decide_tool(question):
    prompt = f"""Ты — диспетчер инструментов диагностики PostgreSQL.
Доступные инструменты:
1. explain — выполнить EXPLAIN ANALYZE для SQL-запроса. Формат: {{"tool": "explain", "sql": "SELECT ..."}}
2. check_indexes — проверить индексы таблицы. Формат: {{"tool": "check_indexes", "table": "orders"}}
3. none — если инструмент не нужен. Формат: {{"tool": "none"}}

Схема таблицы orders: id (serial), customer_id (int), amount (numeric), created_at (timestamp).
Вопрос DBA: {question}

Верни ТОЛЬКО JSON без пояснений."""
    data = json.dumps({"model": GEN_MODEL, "prompt": prompt, "stream": False}).encode()
    req = urllib.request.Request(OLLAMA_GEN, data=data, headers={"Content-Type": "application/json"})
    with urllib.request.urlopen(req) as resp:
        raw = json.loads(resp.read())["response"]
    match = re.search(r'\{.*\}', raw, re.DOTALL)
    if match:
        try:
            return json.loads(match.group(0))
        except json.JSONDecodeError:
            pass
    return {"tool": "none"}

def generate_answer(query, context_chunks, tool_result=None):
    context = "\n\n".join(f"[{src}] {txt}" for src, txt, _ in context_chunks)
    tool_info = f"\n\nРезультат инструмента:\n{tool_result}" if tool_result else ""
    prompt = f"""Ты — ассистент диагностики PostgreSQL. Ответь на вопрос, опираясь на контекст и результат инструмента.
Если информации недостаточно, скажи об этом и предложи общие рекомендации.

Контекст:
{context}{tool_info}

Вопрос: {query}

Ответ:"""
    data = json.dumps({"model": GEN_MODEL, "prompt": prompt, "stream": False}).encode()
    req = urllib.request.Request(OLLAMA_GEN, data=data, headers={"Content-Type": "application/json"})
    with urllib.request.urlopen(req) as resp:
        return json.loads(resp.read())["response"]

if __name__ == "__main__":
    question = " ".join(sys.argv[1:]) if len(sys.argv) > 1 else "Почему запрос к orders стал медленным?"
    print(f"Вопрос: {question}\n")
    chunks = search_knowledge(question, top_k=5)
    print("Найденные фрагменты базы знаний:")
    for src, txt, dist in chunks:
        print(f"  [{src}] расстояние={dist:.4f} | {txt[:80]}...")
    decision = decide_tool(question)
    print("\nРешение LLM:", json.dumps(decision, ensure_ascii=False))
    tool_result = None
    if decision.get("tool") == "explain":
        tool_result = tool_explain(decision["sql"])
        print("\nРезультат EXPLAIN ANALYZE:\n", tool_result)
    elif decision.get("tool") == "check_indexes":
        tool_result = tool_check_indexes(decision["table"])
        print("\nРезультат проверки индексов:\n", tool_result)
    print("\nОтвет ассистента:\n")
    print(generate_answer(question, chunks, tool_result))
