from fastapi import APIRouter, UploadFile, File, Form, Depends
from sqlalchemy.orm import Session

from db.database import get_db
from services.tsv_service import parse_and_create_table
from services.tsv_service import list_all_tables

router = APIRouter()


@router.post("/api/upload")
async def upload(
    file: UploadFile = File(...),
    table_name: str = Form(...),
    project_no: str = Form(""),
    genome_name: str = Form(""),
    upload_date: str = Form(""),
    db: Session = Depends(get_db),
):
    """上传 TSV 文件，创建对应数据表并写入元数据"""

    content = await file.read()

    result = parse_and_create_table(
        db=db,
        file_content=content,
        filename=file.filename or "upload.tsv",
        table_name=table_name,
        project_no=project_no,
        genome_name=genome_name,
        upload_date=upload_date,
    )

    return result


@router.get("/api/tables")
def tables(db: Session = Depends(get_db)):
    """获取所有批次列表"""
    return list_all_tables(db)