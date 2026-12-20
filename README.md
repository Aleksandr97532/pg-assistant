> Локальный ассистент диагностики PostgreSQL: RAG на pgvector + Ollama + вызов EXPLAIN и проверки индексов. Данные не покидают машину.

# PostgreSQL Diagnostic Assistant (pgvector + local LLM)

Локальный ассистент диагностики PostgreSQL: RAG на pgvector + Ollama + вызов диагностических инструментов (EXPLAIN, check_indexes).

## Архитектура
- PostgreSQL 15 + pgvector — хранение базы знаний и векторов
- Ollama + Qwen2.5-Coder 7B — генерация ответов
- nomic-embed-text — эмбеддинги (768 dim)
- Python CLI — оркестрация RAG + инструментов

## Быстрый старт
1. Установить PostgreSQL 15, pgvector, Ollama
2. Загрузить модели: `ollama pull qwen2.5-coder:7b && ollama pull nomic-embed-text`
3. Создать БД: `createdb pg_assistant && psql -d pg_assistant -c "CREATE EXTENSION vector;"`
4. Наполнить базу знаний: `python3 src/load_kb.py`
5. Запустить: `python3 src/assistant.py "Почему запрос к orders стал медленным?"`

## Демонстрация "до/после"
**До**: DBA вручную выполняет EXPLAIN ANALYZE, проверяет индексы, ищет в документации.
**После**: ассистент сам находит релевантные фрагменты, вызывает EXPLAIN, генерирует рекомендации.

## Пример вывода
(вставить вывод из assistant.py)
