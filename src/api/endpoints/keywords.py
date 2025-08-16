from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session
from typing import List, Optional, Dict, Any

from src.models.database import get_db
from src.models.models import KeywordCreate, KeywordResponse
from src.core.keyword_manager import KeywordManager
from src.utils.logger import app_logger
from src.utils.exceptions import DatabaseException

router = APIRouter()


@router.get("/", response_model=List[KeywordResponse])
async def get_keywords(
    active_only: bool = Query(False, description="Filter to only active keywords"),
    limit: Optional[int] = Query(None, description="Limit number of results"),
    db: Session = Depends(get_db)
):
    """Get all keywords with optional filtering"""
    try:
        keyword_manager = KeywordManager(db)
        keywords = keyword_manager.get_keywords(active_only=active_only, limit=limit)
        return keywords
    except DatabaseException as e:
        app_logger.error(f"Database error getting keywords: {e}")
        raise HTTPException(status_code=500, detail=str(e))
    except Exception as e:
        app_logger.error(f"Unexpected error getting keywords: {e}")
        raise HTTPException(status_code=500, detail="Internal server error")


@router.post("/", response_model=KeywordResponse)
async def create_keyword(
    keyword_data: KeywordCreate,
    db: Session = Depends(get_db)
):
    """Create a new keyword"""
    try:
        keyword_manager = KeywordManager(db)
        keyword = keyword_manager.create_keyword(keyword_data)
        return keyword
    except DatabaseException as e:
        if "already exists" in str(e):
            raise HTTPException(status_code=409, detail=str(e))
        app_logger.error(f"Database error creating keyword: {e}")
        raise HTTPException(status_code=500, detail=str(e))
    except Exception as e:
        app_logger.error(f"Unexpected error creating keyword: {e}")
        raise HTTPException(status_code=500, detail="Internal server error")


@router.get("/{keyword_id}", response_model=KeywordResponse)
async def get_keyword(
    keyword_id: int,
    db: Session = Depends(get_db)
):
    """Get a specific keyword by ID"""
    try:
        keyword_manager = KeywordManager(db)
        keyword = keyword_manager.get_keyword_by_id(keyword_id)
        
        if not keyword:
            raise HTTPException(status_code=404, detail="Keyword not found")
            
        return keyword
    except HTTPException:
        raise
    except DatabaseException as e:
        app_logger.error(f"Database error getting keyword {keyword_id}: {e}")
        raise HTTPException(status_code=500, detail=str(e))
    except Exception as e:
        app_logger.error(f"Unexpected error getting keyword {keyword_id}: {e}")
        raise HTTPException(status_code=500, detail="Internal server error")


@router.put("/{keyword_id}", response_model=KeywordResponse)
async def update_keyword(
    keyword_id: int,
    keyword_data: KeywordCreate,
    db: Session = Depends(get_db)
):
    """Update an existing keyword"""
    try:
        keyword_manager = KeywordManager(db)
        keyword = keyword_manager.update_keyword(keyword_id, keyword_data)
        
        if not keyword:
            raise HTTPException(status_code=404, detail="Keyword not found")
            
        return keyword
    except HTTPException:
        raise
    except DatabaseException as e:
        if "already exists" in str(e):
            raise HTTPException(status_code=409, detail=str(e))
        app_logger.error(f"Database error updating keyword {keyword_id}: {e}")
        raise HTTPException(status_code=500, detail=str(e))
    except Exception as e:
        app_logger.error(f"Unexpected error updating keyword {keyword_id}: {e}")
        raise HTTPException(status_code=500, detail="Internal server error")


@router.delete("/{keyword_id}")
async def delete_keyword(
    keyword_id: int,
    db: Session = Depends(get_db)
):
    """Delete a keyword and all associated data"""
    try:
        keyword_manager = KeywordManager(db)
        success = keyword_manager.delete_keyword(keyword_id)
        
        if not success:
            raise HTTPException(status_code=404, detail="Keyword not found")
            
        return {"message": "Keyword deleted successfully"}
    except HTTPException:
        raise
    except DatabaseException as e:
        app_logger.error(f"Database error deleting keyword {keyword_id}: {e}")
        raise HTTPException(status_code=500, detail=str(e))
    except Exception as e:
        app_logger.error(f"Unexpected error deleting keyword {keyword_id}: {e}")
        raise HTTPException(status_code=500, detail="Internal server error")


@router.post("/{keyword_id}/toggle", response_model=KeywordResponse)
async def toggle_keyword_status(
    keyword_id: int,
    db: Session = Depends(get_db)
):
    """Toggle active status of a keyword"""
    try:
        keyword_manager = KeywordManager(db)
        keyword = keyword_manager.toggle_keyword_status(keyword_id)
        
        if not keyword:
            raise HTTPException(status_code=404, detail="Keyword not found")
            
        return keyword
    except HTTPException:
        raise
    except DatabaseException as e:
        app_logger.error(f"Database error toggling keyword {keyword_id}: {e}")
        raise HTTPException(status_code=500, detail=str(e))
    except Exception as e:
        app_logger.error(f"Unexpected error toggling keyword {keyword_id}: {e}")
        raise HTTPException(status_code=500, detail="Internal server error")


@router.get("/{keyword_id}/statistics")
async def get_keyword_statistics(
    keyword_id: int,
    days: int = Query(30, description="Number of days to analyze", ge=1, le=365),
    db: Session = Depends(get_db)
):
    """Get comprehensive statistics for a keyword"""
    try:
        keyword_manager = KeywordManager(db)
        statistics = keyword_manager.get_keyword_statistics(keyword_id, days)
        return statistics
    except DatabaseException as e:
        if "not found" in str(e):
            raise HTTPException(status_code=404, detail=str(e))
        app_logger.error(f"Database error getting keyword statistics: {e}")
        raise HTTPException(status_code=500, detail=str(e))
    except Exception as e:
        app_logger.error(f"Unexpected error getting keyword statistics: {e}")
        raise HTTPException(status_code=500, detail="Internal server error")


@router.post("/initialize")
async def initialize_default_keywords(db: Session = Depends(get_db)):
    """Initialize default keywords from configuration"""
    try:
        keyword_manager = KeywordManager(db)
        keywords = keyword_manager.initialize_default_keywords()
        return {
            "message": "Default keywords initialized",
            "keywords_created": len(keywords),
            "keywords": keywords
        }
    except DatabaseException as e:
        app_logger.error(f"Database error initializing keywords: {e}")
        raise HTTPException(status_code=500, detail=str(e))
    except Exception as e:
        app_logger.error(f"Unexpected error initializing keywords: {e}")
        raise HTTPException(status_code=500, detail="Internal server error")


@router.post("/bulk-priority")
async def bulk_update_priority(
    priorities: Dict[int, int],
    db: Session = Depends(get_db)
):
    """Update priorities for multiple keywords"""
    try:
        # Validate priorities
        for keyword_id, priority in priorities.items():
            if not isinstance(keyword_id, int) or not isinstance(priority, int):
                raise HTTPException(
                    status_code=400, 
                    detail="All keyword IDs and priorities must be integers"
                )
            if priority < 1 or priority > 5:
                raise HTTPException(
                    status_code=400, 
                    detail="Priority must be between 1 and 5"
                )
                
        keyword_manager = KeywordManager(db)
        updated_keywords = keyword_manager.bulk_update_priority(priorities)
        
        return {
            "message": "Priorities updated successfully",
            "keywords_updated": len(updated_keywords),
            "keywords": updated_keywords
        }
    except HTTPException:
        raise
    except DatabaseException as e:
        app_logger.error(f"Database error updating priorities: {e}")
        raise HTTPException(status_code=500, detail=str(e))
    except Exception as e:
        app_logger.error(f"Unexpected error updating priorities: {e}")
        raise HTTPException(status_code=500, detail="Internal server error")