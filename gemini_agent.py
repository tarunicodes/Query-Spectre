"""Gemini prompts for SQL generation and grounded result explanation."""

import json
import os
import re
from typing import Any

from dotenv import load_dotenv
from google import genai

load_dotenv()


def _clean_json_text(text: str) -> str:
    """Remove code fences or extra prose so only the JSON payload remains."""
    cleaned = text.strip()
    if cleaned.startswith("```"):
        cleaned = cleaned.split("\n", 1)[1].rsplit("```", 1)[0].strip()
    start = cleaned.find("{")
    end = cleaned.rfind("}")
    if start != -1 and end != -1 and end > start:
        cleaned = cleaned[start : end + 1]
    return cleaned


def _client() -> genai.Client:
    api_key = os.getenv("GEMINI_API_KEY")
    if not api_key:
        raise RuntimeError("Missing required environment variable: GEMINI_API_KEY")
    return genai.Client(api_key=api_key)


def _model() -> str:
    return os.getenv("GEMINI_MODEL", "gemini-3.6-flash")


def _json_response(prompt: str) -> dict[str, Any]:
    client = _client()
    try:
        response = client.models.generate_content(
            model=_model(),
            contents=prompt,
            config={"temperature": 0, "response_mime_type": "application/json"},
        )
    finally:
        client.close()
    text = _clean_json_text(response.text)
    return json.loads(text)


def normalize_sql(sql: str) -> str:
    """Normalize SQL to a single Oracle-safe SELECT statement without terminators."""
    if not sql:
        return ""
    cleaned = sql.strip()
    cleaned = _clean_json_text(cleaned)
    cleaned = cleaned.replace("\r", " ")
    cleaned = re.sub(r"(?is)^\s*(?:sql\s*[:=]\s*)?", "", cleaned)
    cleaned = cleaned.strip()
    if cleaned.endswith(";"):
        cleaned = cleaned[:-1].rstrip()
    cleaned = cleaned.strip()
    if cleaned.startswith("```"):
        cleaned = cleaned.strip("`")
    return cleaned.strip()


def generate_sql(question: str, schema: str, previous_error: str | None = None, previous_sql: str | None = None) -> str:
    correction = ""
    if previous_error:
        correction += f"\nPrevious Oracle syntax error: {previous_error}"
    if previous_sql:
        correction += f"\nPrevious generated SQL: {previous_sql}"
    correction += "\nFix the SQL and keep it Oracle XE compatible for legacy Oracle Database. Do not add a trailing semicolon. Do not use LIMIT, TOP, OFFSET, FETCH FIRST, or FETCH NEXT. Do not use ORDER BY + ROWNUM patterns, which fail in Oracle XE. For highest/lowest queries, use a MAX()/MIN() aggregate over a subquery or aggregate result, not ROWNUM wrapping. Use the same alias consistently between inner and outer queries."
    prompt = f"""You are generating Oracle SQL only.
Rules:
- Use only the tables and columns from the schema.
- Return exactly one valid read-only SELECT or WITH query.
- Use Oracle syntax that works in Oracle XE and Oracle Database.
- No trailing semicolon.
- No DML/DDL or multiple statements.
- No LIMIT, TOP, OFFSET, FETCH FIRST, FETCH NEXT, ROW_NUMBER(), or similar modern syntax.
- Do not use ORDER BY + ROWNUM top-1 patterns in Oracle XE; they often fail with ORA-00933.
- For highest/lowest queries, use a classic Oracle pattern: compute the aggregate in a subquery, then select the MAX()/MIN() of that aggregate in the outer query.
- Example pattern for highest average salary by department:
  SELECT d.department_name, x.avg_salary
  FROM departments d
  JOIN (
      SELECT e.department_id, AVG(e.salary) AS avg_salary
      FROM employees e
      GROUP BY e.department_id
  ) x ON d.department_id = x.department_id
  WHERE x.avg_salary = (
      SELECT MAX(avg_salary)
      FROM (
          SELECT AVG(e.salary) AS avg_salary
          FROM employees e
          GROUP BY e.department_id
      )
  )
- Use JOIN ... ON ... for joins; do not use comma joins unless truly required.
- Use proper clause order inside each query: SELECT ... FROM ... WHERE ... GROUP BY ... HAVING ... ORDER BY ...
- Qualify column names when joins are used.
- For aggregate questions, use aggregate functions and GROUP BY/HAVING correctly.
- Keep aliases consistent between inner and outer query blocks.
- If the question is not answerable from the schema, return {{"sql": ""}}.
- Return valid JSON strictly as {{"sql": "SELECT ..."}} with no additional text.
Question: {question}
Schema:\n{schema}{correction}"""
    result = _json_response(prompt)
    return normalize_sql(str(result.get("sql", "")).strip())


def explain_result(question: str, sql: str, result: dict[str, Any]) -> str:
    prompt = f"""Answer the user's database question using only the query result below.
Never guess or add facts. If rows are empty, say the database returned no matching data.
Be concise and clear for a beginner. Mention when the data is unavailable.
Question: {question}
SQL: {sql}
Result JSON: {json.dumps(result, default=str)}"""
    client = _client()
    try:
        response = client.models.generate_content(
            model=_model(), contents=prompt, config={"temperature": 0.2}
        )
    finally:
        client.close()
    return response.text.strip()