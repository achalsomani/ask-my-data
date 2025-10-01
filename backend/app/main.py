from __future__ import annotations

from io import BytesIO
from typing import Any, Dict, List, Tuple
import duckdb
import pyarrow as pa
import pyarrow.parquet as pq
from fastapi import FastAPI, File, HTTPException, UploadFile
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
import pandas as pd
import json as pyjson
import pyarrow as pa
import os
import dotenv
import re

dotenv.load_dotenv()

MAX_FILE_BYTES: int = 10 * 1024 * 1024  # 10MB


class UploadResponse(BaseModel):
    """Response for successful dataset upload."""

    session_id: str
    columns: List[str]
    rows: List[List[Any]]


app = FastAPI(title="Ask My Data Backend")

# Allow local Next.js dev by default
app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:3000"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


# In-memory session store: session_id -> Arrow Table
SESSION_STORE: Dict[str, pa.Table] = {}


def _validate_file(file: UploadFile, size: int) -> str:
    """Validate file constraints and return format ('parquet' or 'csv')."""

    name = file.filename or ""
    lower = name.lower()
    if not (lower.endswith(".parquet") or lower.endswith(".csv")):
        raise HTTPException(
            status_code=400, detail="Only .parquet or .csv files are supported"
        )
    if size > MAX_FILE_BYTES:
        raise HTTPException(status_code=400, detail="File too large (max 10MB)")
    return "parquet" if lower.endswith(".parquet") else "csv"


def _read_file_to_arrow(data: bytes, fmt: str) -> pa.Table:
    """Read file bytes into an Arrow Table safely."""

    buf = BytesIO(data)
    try:
        if fmt == "parquet":
            return pq.read_table(buf)
        else:  # CSV
            # Use DuckDB to infer types and convert to Arrow
            con = duckdb.connect()
            try:
                # Read CSV with pandas and convert to Arrow Table
                df = pd.read_csv(BytesIO(data))
                return pa.Table.from_pandas(df)
            finally:
                con.close()
    except Exception as exc:
        raise HTTPException(status_code=400, detail=f"Invalid {fmt.upper()}: {exc}")


def _sample_table(
    table_or_reader: Any, limit: int = 1000
) -> Tuple[List[str], List[List[Any]]]:
    """Return column names and first N rows as Python lists.

    Accepts a PyArrow Table or a RecordBatchReader.
    """

    if hasattr(table_or_reader, "read_all"):
        table = table_or_reader.read_all()
    else:
        table = table_or_reader

    columns = [str(f.name) for f in table.schema]
    head = table.slice(0, min(limit, table.num_rows))
    # Convert to rows for transport
    batch = head.to_pydict()
    rows: List[List[Any]] = []
    num_rows = head.num_rows
    for i in range(num_rows):
        rows.append([batch[col][i] for col in columns])
    return columns, rows


@app.post("/api/upload", response_model=UploadResponse)
async def upload_dataset(file: UploadFile = File(...)) -> UploadResponse:
    """Upload a Parquet file, store session, and return a preview."""

    data = await file.read()
    fmt = _validate_file(file, len(data))

    table = _read_file_to_arrow(data, fmt)

    # Convert to Table if it's a RecordBatchReader
    if hasattr(table, "read_all"):
        table = table.read_all()

    columns, rows = _sample_table(table)

    # Create a session token and store the table
    # Using DuckDB to generate a UUID avoids adding extra deps
    session_id: str = duckdb.sql("SELECT uuid()::VARCHAR").fetchone()[0]
    SESSION_STORE[session_id] = table

    return UploadResponse(session_id=session_id, columns=columns, rows=rows)


class QueryRequest(BaseModel):
    """SQL query against stored session."""

    session_id: str
    sql: str


class QueryResponse(BaseModel):
    """Query results as rows and columns."""

    columns: List[str]
    rows: List[List[Any]]


@app.post("/api/query", response_model=QueryResponse)
async def query_dataset(payload: QueryRequest) -> QueryResponse:
    """Run a SQL query against the in-memory session table."""

    table = SESSION_STORE.get(payload.session_id)
    if table is None:
        raise HTTPException(status_code=404, detail="Session not found")

    # Register Arrow Table in DuckDB and run the query
    con = duckdb.connect()
    try:
        # Convert to Table if it's a RecordBatchReader
        if hasattr(table, "read_all"):
            table = table.read_all()

        con.register("uploaded", table)
        rel = con.sql(payload.sql)
        result_tbl = rel.arrow()
        if hasattr(result_tbl, "read_all"):
            result_tbl = result_tbl.read_all()
        columns, rows = _sample_table(result_tbl)
        return QueryResponse(columns=columns, rows=rows)
    except Exception as exc:
        raise HTTPException(status_code=400, detail=f"Query error: {exc}")
    finally:
        con.close()


class ResetRequest(BaseModel):
    session_id: str


@app.post("/api/reset", response_model=QueryResponse)
async def reset_dataset(payload: ResetRequest) -> QueryResponse:
    """Return the original uploaded dataset preview for the session."""

    table = SESSION_STORE.get(payload.session_id)
    if table is None:
        raise HTTPException(status_code=404, detail="Session not found")
    columns, rows = _sample_table(table)
    return QueryResponse(columns=columns, rows=rows)


@app.get("/healthz")
async def healthz() -> Dict[str, str]:
    """Liveness check."""

    return {"status": "ok"}


class LlmSqlRequest(BaseModel):
    session_id: str
    prompt: str


class LlmSqlResponse(BaseModel):
    sql: str
    visualization: str | None  # kept for back-compat but move to /api/llm/viz
    reason: str | None


# No heuristic SQL generation – LLM decides based on provided schema


def _env_openai_key() -> str | None:
    # Support both cases to be forgiving
    return os.getenv("OPENAI_API_KEY") or os.getenv("openai_api_key")


async def _openai_generate_sql(prompt: str, schema: str, columns: list[str]) -> str:
    api_key = _env_openai_key()
    if not api_key:
        raise HTTPException(status_code=500, detail="OPENAI_API_KEY is not configured")
    try:
        from openai import OpenAI  # type: ignore

        client = OpenAI(api_key=api_key)
        system = (
            "You generate SQL for DuckDB using table `uploaded`.\n"
            "Respond with STRICT JSON only (no code fences): {ok:boolean, sql:string|null, error:string|null}.\n"
            "Constraints: SELECT-only; single statement; no semicolons; no comments.\n"
            "Use EXACT column names from the provided list; match user input case-insensitively but output exact names.\n"
            "If user asks for columns not in the list, set ok=false with a concise error listing unknown columns."
        )
        user_msg = (
            "Table: uploaded\nColumns: "
            + ", ".join(columns)
            + "\nSchema (name type per line):\n"
            + schema
            + "\n\nUser request:\n"
            + prompt
        )
        resp = client.chat.completions.create(
            model=os.getenv("OPENAI_MODEL", "gpt-4o-mini"),
            messages=[
                {"role": "system", "content": system},
                {"role": "user", "content": user_msg},
            ],
            temperature=0.1,
        )
        import json as pyjson

        content = (resp.choices[0].message.content or "").strip()
        # Strip any code fences and normalize JSON
        if content.startswith("```"):
            content = content.strip("`")
            if content.lower().startswith("json"):
                content = content[4:].strip()

        # Normalize to valid JSON: quote all property names, ensure double quotes
        import re

        content = re.sub(r"(\w+):", r'"\1":', content)  # quote property names
        content = content.replace("'", '"')  # standardize on double quotes
        try:
            obj = pyjson.loads(content)
        except Exception:
            raise HTTPException(
                status_code=502,
                detail=f"Could not parse LLM response as JSON: {content}",
            )
        if not obj.get("ok"):
            raise HTTPException(
                status_code=400, detail=obj.get("error") or "Could not generate SQL"
            )
        sql = (obj.get("sql") or "").strip()
        if not sql.lower().startswith("select") or ";" in sql:
            raise HTTPException(
                status_code=400,
                detail="Generated SQL invalid (must be SELECT, no semicolons)",
            )
        return sql
    except Exception:
        raise


@app.post("/api/llm/sql", response_model=LlmSqlResponse)
async def llm_to_sql(payload: LlmSqlRequest) -> LlmSqlResponse:
    # Build a minimal schema string from session
    table = SESSION_STORE.get(payload.session_id)
    if table is None:
        raise HTTPException(
            status_code=404, detail="Session not found for SQL generation"
        )
    cols = [str(f.name) for f in table.schema]
    schema_lines = "\n".join([f"{f.name} {f.type}" for f in table.schema])
    sql = await _openai_generate_sql(payload.prompt, schema_lines, cols)
    # Validate against current session by preparing query (limit 0)
    con = duckdb.connect()
    try:
        con.register("uploaded", table)
        _ = con.sql(f"SELECT * FROM ({sql}) LIMIT 0").fetchall()
    except Exception as exc:
        raise HTTPException(
            status_code=400, detail=f"SQL not valid for current schema: {exc}"
        )
    finally:
        con.close()
    return LlmSqlResponse(sql=sql, visualization=None, reason=None)


class VizRequest(BaseModel):
    columns: List[str]
    sql: str


class VizResponse(BaseModel):
    type: str | None  # "bar" | "line"
    x: str | None
    y: str | None
    reason: str | None


async def _openai_plan_viz(columns: list[str], sql: str) -> VizResponse:
    api_key = _env_openai_key()
    if not api_key:
        raise HTTPException(status_code=500, detail="OPENAI_API_KEY is not configured")
    try:
        from openai import OpenAI  # type: ignore
        import json as pyjson

        client = OpenAI(api_key=api_key)
        system = (
            "You decide visualization for SQL result columns. Output strict JSON with keys:\n"
            '{"type": "bar|line|none", "x": string|null, "y": string|null}.\n'
            "Rules:\n"
            "1. For aggregations (AVG/SUM/COUNT), use bar chart with category on x, metric on y\n"
            "2. For time series, use line chart with date on x, metric on y\n"
            "3. For single values or non-plottable results, return type:none\n"
            "4. x/y MUST be exact column names from the result set\n"
            "Example: For 'SELECT product, AVG(profit) AS avg_profit ...' return:\n"
            '{"type": "bar", "x": "product", "y": "avg_profit"}'
        )
        user_msg = f"Columns: {columns}\nSQL: {sql}"
        resp = client.chat.completions.create(
            model=os.getenv("OPENAI_MODEL", "gpt-4o-mini"),
            messages=[
                {"role": "system", "content": system},
                {"role": "user", "content": user_msg},
            ],
            temperature=0,
        )
        content = (resp.choices[0].message.content or "").strip()
        # Strip code fences and normalize JSON
        if content.startswith("```"):
            content = content.strip("`")
            if content.lower().startswith("json"):
                content = content[4:].strip()

        # Normalize to valid JSON

        content = re.sub(r"(\w+):", r'"\1":', content)  # quote property names
        content = content.replace("'", '"')  # standardize on double quotes

        try:
            obj = pyjson.loads(content)
            t = obj.get("type")
            x = obj.get("x")
            y = obj.get("y")
        except Exception:
            return VizResponse(
                type=None,
                x=None,
                y=None,
                reason="Could not parse visualization response",
            )

        if t in {"bar", "line"} and isinstance(x, str) and isinstance(y, str):
            return VizResponse(type=t, x=x, y=y, reason=None)
        return VizResponse(
            type=None, x=None, y=None, reason="Visualization not possible"
        )
    except Exception:
        raise


@app.post("/api/llm/viz", response_model=VizResponse)
async def plan_viz(req: VizRequest) -> VizResponse:
    return await _openai_plan_viz(req.columns, req.sql)


if __name__ == "__main__":
    import uvicorn

    uvicorn.run(app, host="0.0.0.0", port=8000)
