from fastapi import APIRouter, Depends, HTTPException, Query
from fastapi.responses import PlainTextResponse
from sqlalchemy.orm import Session

from db.database import get_db
from services.tsv_service import query_table, export_table_tsv, query_by_genome

router = APIRouter()


@router.get("/api/tables/{table_name}")
def get_table(
    table_name: str,
    page: int = Query(1, ge=1),
    size: int = Query(20, ge=1, le=200),
    db: Session = Depends(get_db),
):
    """按表名（批次名）查询表数据，包含元数据 + 测序结果"""
    result = query_table(db, table_name, page=page, size=size)
    if result is None:
        raise HTTPException(
            status_code=404,
            detail=f"批次 \"{table_name}\" 不在数据库中",
        )
    return result


@router.get("/api/batches")
def get_by_genome(
    genome_name: str = Query(...),
    page: int = Query(1, ge=1),
    size: int = Query(20, ge=1, le=200),
    db: Session = Depends(get_db),
):
    """按基因组名称查询，相同基因组的所有批次合并展示"""
    result = query_by_genome(db, genome_name, page=page, size=size)
    if result is None:
        raise HTTPException(
            status_code=404,
            detail=f"基因组 \"{genome_name}\" 没有找到对应批次",
        )
    return result


@router.get("/api/tables/{table_name}/export")
def export(
    table_name: str,
    db: Session = Depends(get_db),
):
    """导出表数据为 TSV"""
    try:
        content, safe_name = export_table_tsv(db, table_name)
    except ValueError as e:
        raise HTTPException(status_code=404, detail=str(e))

    return PlainTextResponse(
        content=content,
        media_type="text/tab-separated-values",
        headers={"Content-Disposition": f'attachment; filename="{safe_name}.tsv"'},
    )