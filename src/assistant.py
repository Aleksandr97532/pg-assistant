import sys, json
from llm_client import LLMClient
from tools_io import get_pg_stat_io, analyze_io, format_io_report

IO_SYSTEM = (
    "Ты — DBA-ассистент по I/O-диагностике PostgreSQL 18. "
    "Тебе дан анализ pg_stat_io с байтовыми метриками. "
    "Объясни: где узкое место I/O (чтение таблиц? WAL? bulkread/bulkwrite?), "
    "эффективно ли объединение I/O (средний размер операции vs оптимальные 64KB для SSD), "
    "какие параметры проверить (io_combine_limit, shared_buffers, effective_io_concurrency). "
    "Не пересказывай цифры списком — интерпретируй их. Ссылайся на конкретные строки."
)

def route(question):
    q = question.lower()
    if any(k in q for k in ["pg_stat_io", "i/o", "io", "ввод", "вывод", "чтени", "запис", "wal"]):
        return "io"
    return "general"

def io_diagnose(question):
    rows = get_pg_stat_io()
    if not rows:
        return "pg_stat_io пуст — нет данных I/O."
    analysis = analyze_io(rows)
    report = format_io_report(analysis)
    llm = LLMClient()
    return llm.generate(report + "\n\nВопрос: " + question, system=IO_SYSTEM)

if __name__ == "__main__":
    question = " ".join(sys.argv[1:]) if len(sys.argv) > 1 else "Где узкое место I/O?"
    print(f"Вопрос: {question}\n")
    r = route(question)
    print(f"Маршрут: {r}\n")
    if r == "io":
        print(io_diagnose(question))
    else:
        llm = LLMClient()
        print(llm.generate(question))
