from fastapi import APIRouter, HTTPException, Query, BackgroundTasks
from typing import Dict, Any, Optional
from pydantic import BaseModel

from src.jobs.scheduler import (
    get_scheduler_status,
    reschedule_job,
    pause_job,
    resume_job,
    trigger_job_now
)
from src.jobs.tasks import manual_full_pipeline_task, cleanup_old_data_task
from src.utils.logger import app_logger

router = APIRouter()


class RescheduleRequest(BaseModel):
    cron_expression: str


@router.get("/status")
async def get_status():
    """Get current scheduler status and job information"""
    try:
        status = get_scheduler_status()
        return status
    except Exception as e:
        app_logger.error(f"Error getting scheduler status: {e}")
        raise HTTPException(status_code=500, detail="Failed to get scheduler status")


@router.post("/jobs/{job_id}/reschedule")
async def reschedule_job_endpoint(
    job_id: str,
    request: RescheduleRequest
):
    """Reschedule a specific job with a new cron expression"""
    try:
        result = reschedule_job(job_id, request.cron_expression)
        
        if result["success"]:
            return result
        else:
            raise HTTPException(status_code=400, detail=result["error"])
            
    except HTTPException:
        raise
    except Exception as e:
        app_logger.error(f"Error rescheduling job {job_id}: {e}")
        raise HTTPException(status_code=500, detail="Failed to reschedule job")


@router.post("/jobs/{job_id}/pause")
async def pause_job_endpoint(job_id: str):
    """Pause a specific job"""
    try:
        result = pause_job(job_id)
        
        if result["success"]:
            return result
        else:
            raise HTTPException(status_code=400, detail=result["error"])
            
    except HTTPException:
        raise
    except Exception as e:
        app_logger.error(f"Error pausing job {job_id}: {e}")
        raise HTTPException(status_code=500, detail="Failed to pause job")


@router.post("/jobs/{job_id}/resume")
async def resume_job_endpoint(job_id: str):
    """Resume a paused job"""
    try:
        result = resume_job(job_id)
        
        if result["success"]:
            return result
        else:
            raise HTTPException(status_code=400, detail=result["error"])
            
    except HTTPException:
        raise
    except Exception as e:
        app_logger.error(f"Error resuming job {job_id}: {e}")
        raise HTTPException(status_code=500, detail="Failed to resume job")


@router.post("/jobs/{job_id}/trigger")
async def trigger_job_endpoint(job_id: str):
    """Trigger a job to run immediately"""
    try:
        result = trigger_job_now(job_id)
        
        if result["success"]:
            return result
        else:
            raise HTTPException(status_code=400, detail=result["error"])
            
    except HTTPException:
        raise
    except Exception as e:
        app_logger.error(f"Error triggering job {job_id}: {e}")
        raise HTTPException(status_code=500, detail="Failed to trigger job")


@router.post("/pipeline/run")
async def run_full_pipeline(background_tasks: BackgroundTasks):
    """Run the complete pipeline manually: scraping -> analysis -> email"""
    try:
        # Run pipeline in background
        background_tasks.add_task(manual_full_pipeline_task)
        
        return {
            "message": "Full pipeline started in background",
            "steps": ["scraping", "analysis", "email"],
            "status": "started"
        }
        
    except Exception as e:
        app_logger.error(f"Error starting full pipeline: {e}")
        raise HTTPException(status_code=500, detail="Failed to start pipeline")


@router.post("/cleanup")
async def cleanup_old_data(
    background_tasks: BackgroundTasks,
    days_to_keep: int = Query(30, description="Days of data to keep", ge=7, le=365)
):
    """Cleanup old data to maintain database size"""
    try:
        # Run cleanup in background
        background_tasks.add_task(cleanup_old_data_task, days_to_keep)
        
        return {
            "message": f"Cleanup task started - will keep {days_to_keep} days of data",
            "days_to_keep": days_to_keep,
            "status": "started"
        }
        
    except Exception as e:
        app_logger.error(f"Error starting cleanup task: {e}")
        raise HTTPException(status_code=500, detail="Failed to start cleanup task")