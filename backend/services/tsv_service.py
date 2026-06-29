import io
import re

import pandas as pd
from sqlalchemy import text
from sqlalchemy.orm import Session

from models.metadata import Metadata


# ---- 合法的 PostgreSQL 标识符 ----
_IDENT_RE = re.compile(r"^[a-zA-Z][a-zA-Z0-9_]*$")


def _sanitize_table_name(name: str) -> str:
    """确保表名安全，防止 SQL 注入"""
    if not _IDENT_RE.match(name):
        raise ValueError(
            f"非法表名 \"{name}\"，仅支持以字母开头、字母/数字/下划线组成"
        )
    if len(name) > 63:
        raise ValueError("表名不能超过 63 个字符")
    return name.lower()


def _infer_column_type(series: pd.Series) -> str:
    """根据 DataFrame 列类型映射为 PostgreSQL 类型"""
    col = series.dropna()
    if len(col) == 0:
        return "TEXT"

    if pd.api.types.is_integer_dtype(col):
        return "BIGINT"
    if pd.api.types.is_float_dtype(col):
        return "DOUBLE PRECISION"

    # 尝试判断是否为纯数值字符串
    try:
        pd.to_numeric(col)
        return "DOUBLE PRECISION"
    except (ValueError, TypeError):
        pass

    return "TEXT"


def parse_and_create_table(
    db: Session,
    file_content: bytes,
    filename: str,
    table_name: str,
    project_no: str = "",
    genome_name: str = "",
    upload_date: str = "",
):
    # ---- 解析 TSV ----
    file_stream = io.BytesIO(file_content)

    if filename.endswith((".tsv", ".txt")):
        df = pd.read_csv(file_stream, sep="\t", dtype=str)
    elif filename.endswith(".csv"):
        df = pd.read_csv(file_stream, dtype=str)
    else:
        raise ValueError(f"不支持的文件格式: {filename}")

    # 清洗列名（替换空格/特殊字符为下划线）
    df.columns = [re.sub(r"[^a-zA-Z0-9_]", "_", str(c)).strip("_") for c in df.columns]

    # 确保列名不重复
    seen = {}
    cols = []
    for c in df.columns:
        base = c or "unnamed"
        cols.append(seen.setdefault(base, base))
        if seen[base] != base:
            cnt = list(seen.values()).count(base)
            seen[base] = f"{base}_{cnt}"
            cols[-1] = seen[base]
    df.columns = cols

    if len(df) == 0:
        raise ValueError("TSV 文件为空")

    safe_name = _sanitize_table_name(table_name)

    # ---- 检查 metadata 是否已有同名表 ----
    existing = db.query(Metadata).filter_by(table_name=safe_name).first()
    if existing:
        raise ValueError(f"批次 \"{safe_name}\" 已存在，请使用不同的表名")

    # ---- 动态建表 ----
    col_defs = []
    for col in df.columns:
        pg_type = _infer_column_type(df[col])
        quoted = f'"{col}"'   # 保留大小写
        col_defs.append(f"{quoted} {pg_type}")

    ddl = (
        f'CREATE TABLE IF NOT EXISTS "{safe_name}" ('
        + ", ".join(col_defs)
        + ")"
    )

    # 获取 raw connection 执行 DDL
    raw_conn = db.connection().connection  # psycopg2 connection
    cursor = raw_conn.cursor()
    try:
        cursor.execute(ddl)
    finally:
        cursor.close()

    # ---- 批量插入数据 ----
    if len(df) > 0:
        # 将 NaN 替换为 None
        df = df.where(pd.notnull(df), None)

        # 构建批量 INSERT
        col_quoted = [f'"{c}"' for c in df.columns]
        placeholders = ", ".join(["%s"] * len(df.columns))
        insert_sql = f'INSERT INTO "{safe_name}" ({", ".join(col_quoted)}) VALUES ({placeholders})'

        rows = [tuple(row) for row in df.values.tolist()]
        cursor = raw_conn.cursor()
        try:
            cursor.executemany(insert_sql, rows)
            raw_conn.commit()
        finally:
            cursor.close()

    # ---- 写入元数据 ----
    meta = Metadata(
        table_name=safe_name,
        project_no=project_no,
        genome_name=genome_name,
        upload_date=upload_date if upload_date else None,
        row_count=len(df),
    )
    db.add(meta)
    db.commit()
    db.refresh(meta)

    return {"table_name": safe_name, "columns": list(df.columns), "row_count": len(df)}


def query_table(db: Session, table_name: str, page: int = 1, size: int = 20):
    safe_name = _sanitize_table_name(table_name)

    meta = db.query(Metadata).filter_by(table_name=safe_name).first()
    if not meta:
        return None  # 不存在的批次 → 404

    # 获取列名
    raw_conn = db.connection().connection
    cursor = raw_conn.cursor()
    try:
        cursor.execute(
            """
            SELECT column_name
            FROM information_schema.columns
            WHERE table_name = %s
            ORDER BY ordinal_position
            """,
            (safe_name,),
        )
        columns = [row[0] for row in cursor.fetchall()]

        # 查总数
        cursor.execute(f'SELECT COUNT(*) FROM "{safe_name}"')
        total = cursor.fetchone()[0]

        # 分页查数据
        offset = (page - 1) * size
        cursor.execute(
            f'SELECT * FROM "{safe_name}" ORDER BY 1 LIMIT %s OFFSET %s',
            (size, offset),
        )
        rows = cursor.fetchall()
    finally:
        cursor.close()

    return {
        "metadata": {
            "table_name": meta.table_name,
            "project_no": meta.project_no,
            "genome_name": meta.genome_name,
            "upload_date": str(meta.upload_date) if meta.upload_date else "",
            "row_count": meta.row_count,
            "created_at": str(meta.created_at) if meta.created_at else "",
        },
        "columns": columns,
        "data": [dict(zip(columns, row)) for row in rows],
        "total": total,
        "page": page,
        "size": size,
    }


def export_table_tsv(db: Session, table_name: str) -> tuple[str, str]:
    """返回 (tsv 文本内容, 表名)，供 FileResponse 使用"""
    safe_name = _sanitize_table_name(table_name)

    meta = db.query(Metadata).filter_by(table_name=safe_name).first()
    if not meta:
        raise ValueError("批次不存在")

    raw_conn = db.connection().connection
    cursor = raw_conn.cursor()
    try:
        cursor.execute(f'SELECT * FROM "{safe_name}"')
        rows = cursor.fetchall()

        cursor.execute(
            """
            SELECT column_name
            FROM information_schema.columns
            WHERE table_name = %s
            ORDER BY ordinal_position
            """,
            (safe_name,),
        )
        columns = [row[0] for row in cursor.fetchall()]
    finally:
        cursor.close()

    lines = ["\t".join(columns)]
    for row in rows:
        lines.append("\t".join(str(v) if v is not None else "" for v in row))

    return "\n".join(lines), safe_name


def list_all_tables(db: Session):
    """列出所有已导入的批次"""
    records = db.query(Metadata).order_by(Metadata.created_at.desc()).all()
    return [
        {
            "table_name": r.table_name,
            "project_no": r.project_no,
            "genome_name": r.genome_name,
            "upload_date": str(r.upload_date) if r.upload_date else "",
            "row_count": r.row_count,
            "created_at": str(r.created_at) if r.created_at else "",
        }
        for r in records
    ]

def query_by_genome(db, genome_name: str, page: int = 1, size: int = 20):
    """按基因组名称查询，相同基因组的批次合并展示"""
    from models.metadata import Metadata
    records = (
        db.query(Metadata)
        .filter(Metadata.genome_name == genome_name)
        .order_by(Metadata.created_at.desc())
        .all()
    )
    if not records:
        return None

    table_names = [r.table_name for r in records]
    batch_meta = [
        {
            "table_name": r.table_name,
            "project_no": r.project_no,
            "upload_date": str(r.upload_date) if r.upload_date else "",
            "row_count": r.row_count,
        }
        for r in records
    ]

    raw_conn = db.connection().connection
    cursor = raw_conn.cursor()
    try:
        cursor.execute(
            "SELECT column_name FROM information_schema.columns "
            "WHERE table_name = %s ORDER BY ordinal_position",
            (table_names[0],),
        )
        base_columns = [row[0] for row in cursor.fetchall()]

        all_compatible = True
        for tn in table_names[1:]:
            cursor.execute(
                "SELECT column_name FROM information_schema.columns "
                "WHERE table_name = %s ORDER BY ordinal_position",
                (tn,),
            )
            cols = [row[0] for row in cursor.fetchall()]
            if cols != base_columns:
                all_compatible = False
                break

        if all_compatible:
            col_list = ", ".join(f'"{c}"' for c in base_columns)
            union_parts = [f'SELECT {col_list} FROM "{tn}"' for tn in table_names]
            union_sql = " UNION ALL ".join(union_parts)

            cursor.execute(f"SELECT COUNT(*) FROM ({union_sql}) AS _c")
            total = cursor.fetchone()[0]

            offset = (page - 1) * size
            cursor.execute(
                f"SELECT * FROM ({union_sql}) AS _c ORDER BY 1 LIMIT %s OFFSET %s",
                (size, offset),
            )
            rows = cursor.fetchall()

            return {
                "genome_name": genome_name,
                "batches": batch_meta,
                "batch_count": len(table_names),
                "combined": True,
                "columns": base_columns,
                "data": [dict(zip(base_columns, row)) for row in rows],
                "total": total,
                "page": page,
                "size": size,
            }
        else:
            return {
                "genome_name": genome_name,
                "batches": batch_meta,
                "batch_count": len(table_names),
                "combined": False,
                "columns": [],
                "data": [],
                "total": sum(r.row_count for r in records),
                "page": page,
                "size": size,
            }
    finally:
        cursor.close()
