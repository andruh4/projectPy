from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.future import select

from app.celery_app import send_notification
from app.database import get_db
from app.models import Note, User
from app.schemas import NoteCreate, NoteResponse
from app.security import get_current_user, require_role

router = APIRouter(prefix="/notes", tags=["Заметки"])

@router.post("/", response_model=NoteResponse, status_code=201)
async def create_note(
    note: NoteCreate, 
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    new_note = Note(
        title=note.title,
        content=note.content,
        owner_id=current_user.id
    )
    db.add(new_note)
    await db.commit()
    await db.refresh(new_note)
    
    send_notification.delay(current_user.email, new_note.title) 
    
    return new_note

@router.get("/", response_model=list[NoteResponse])
async def get_my_notes(
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    result = await db.execute(select(Note).where(Note.owner_id == current_user.id))
    return result.scalars().all()

@router.get("/all", response_model=list[NoteResponse])
async def get_all_notes(
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(require_role("admin")) 
):
    result = await db.execute(select(Note))
    return result.scalars().all()

@router.delete("/{note_id}", status_code=204)
async def delete_note(
    note_id: int,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    result = await db.execute(select(Note).where(Note.id == note_id))
    note = result.scalars().first()
    
    if not note:
        raise HTTPException(status_code=404, detail="Заметка не найдена")
    if note.owner_id != current_user.id:
        raise HTTPException(status_code=403, detail="Нет прав на удаление этой заметки")
    
    await db.delete(note)
    await db.commit()
    return None