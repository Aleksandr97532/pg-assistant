import psycopg2, os

DB_DSN = os.getenv("PG_DSN", "dbname=pg_assistant user=srcpostgres host=/tmp")

def get_pg_stat_io():
    """Возвращает строки pg_stat_io с reads/writes/extends > 0."""
    conn = psycopg2.connect(DB_DSN)
    cur = conn.cursor()
    cur.execute("""
        SELECT backend_type, object, context,
               reads, read_bytes, read_time,
               writes, write_bytes, write_time,
               extends, extend_bytes, extend_time
        FROM pg_stat_io
        WHERE reads > 0 OR writes > 0 OR extends > 0
        ORDER BY read_bytes DESC NULLS LAST
    """)
    cols = [d[0] for d in cur.description]
    rows = [dict(zip(cols, r)) for r in cur.fetchall()]
    cur.close()
    conn.close()
    return rows

def analyze_io(rows, optimal_io_bytes=65536):
    """Считает средний размер I/O и сравнивает с оптимальным (по умолчанию 64KB для SSD)."""
    result = []
    for r in rows:
        reads = r.get("reads") or 0
        read_bytes = float(r.get("read_bytes") or 0)
        writes = r.get("writes") or 0
        write_bytes = float(r.get("write_bytes") or 0)
        avg_read = read_bytes / reads if reads else 0
        avg_write = write_bytes / writes if writes else 0
        result.append({
            "backend_type": r["backend_type"],
            "object": r["object"],
            "context": r["context"],
            "reads": reads,
            "read_bytes": read_bytes,
            "avg_read_bytes": avg_read,
            "avg_read_kb": round(avg_read / 1024, 1),
            "writes": writes,
            "write_bytes": write_bytes,
            "avg_write_bytes": avg_write,
            "avg_write_kb": round(avg_write / 1024, 1),
            "io_combine_efficiency_read": round(avg_read / optimal_io_bytes * 100, 1) if optimal_io_bytes else None,
            "io_combine_efficiency_write": round(avg_write / optimal_io_bytes * 100, 1) if optimal_io_bytes else None,
        })
    return result

def format_io_report(analysis):
    """Форматирует анализ в текст для LLM."""
    lines = ["Анализ pg_stat_io (PostgreSQL 18):"]
    for a in analysis:
        lines.append(
            f"- {a['backend_type']} / {a['object']} / {a['context']}: "
            f"reads={a['reads']}, avg_read={a['avg_read_kb']} KB "
            f"(эффективность объединения {a['io_combine_efficiency_read']}% от 64KB), "
            f"writes={a['writes']}, avg_write={a['avg_write_kb']} KB "
            f"(эффективность {a['io_combine_efficiency_write']}%)"
        )
    return "\n".join(lines)

if __name__ == "__main__":
    rows = get_pg_stat_io()
    analysis = analyze_io(rows)
    print(format_io_report(analysis))
