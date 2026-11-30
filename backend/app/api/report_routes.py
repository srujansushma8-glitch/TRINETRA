import os
from pathlib import Path
from fastapi import APIRouter, Depends, HTTPException
from fastapi.responses import FileResponse
from sqlalchemy.orm import Session
from app.config import settings
from app.database import get_db
from app.models import Case, User
from app.auth.security import get_current_user, normalize_role
from app.services.report_service import ReportService
from app.services.audit_service import AuditService

router = APIRouter(prefix="/reports", tags=["Case Intelligence Reports"])

@router.get("/generate/{case_id}")
def generate_pdf_report(
    case_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    case = db.query(Case).filter(Case.id == case_id).first()
    if not case:
        raise HTTPException(status_code=404, detail="Case not found")
    is_privileged = normalize_role(current_user.role) in ("Administrator", "Senior Investigator", "Read-only Auditor")
    if not is_privileged and case.assigned_officer_id != current_user.id:
        raise HTTPException(status_code=403, detail="You are not assigned to this case.")

    report_filename = f"TRINETRA_Case_{case.case_number}_Report.pdf"
    case_dir = Path(settings.UPLOAD_DIR) / f"case_{case.id}"
    case_dir.mkdir(parents=True, exist_ok=True)
    output_path = str(case_dir / report_filename)
    
    ReportService.generate_case_pdf(
        case_id=case.id,
        case_title=case.case_title,
        case_number=case.case_number,
        output_path=output_path
    )
    
    AuditService.log_action(
        db=db,
        actor_username=current_user.username,
        action="EXPORT_PDF_REPORT",
        resource=f"Report:{report_filename}",
        case_id=case.id,
        user_id=current_user.id,
        details="Exported official case intelligence report in PDF format."
    )
    
    headers = {
        "Content-Disposition": f'attachment; filename="{report_filename}"',
        "X-Content-Type-Options": "nosniff",
        "Cache-Control": "private, no-cache, no-store, must-revalidate",
    }
    return FileResponse(
        output_path,
        media_type="application/pdf",
        filename=report_filename,
        headers=headers
    )
