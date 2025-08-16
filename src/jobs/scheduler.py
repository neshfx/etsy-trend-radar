import asyncio
from datetime import datetime
from apscheduler.schedulers.asyncio import AsyncIOScheduler
from apscheduler.triggers.cron import CronTrigger
from apscheduler.executors.asyncio import AsyncIOExecutor
from apscheduler.jobstores.memory import MemoryJobStore

from src.config.settings import settings
from src.utils.logger import app_logger
from src.jobs.tasks import (
    scheduled_scraping_task,
    scheduled_analysis_task,
    scheduled_email_task
)

# Global scheduler instance
scheduler: AsyncIOScheduler = None


def create_scheduler() -> AsyncIOScheduler:
    """Create and configure the APScheduler instance"""
    global scheduler
    
    if scheduler is not None:
        return scheduler
    
    # Configure job stores and executors
    jobstores = {
        'default': MemoryJobStore()
    }
    
    executors = {
        'default': AsyncIOExecutor()
    }
    
    job_defaults = {
        'coalesce': True,  # Combine multiple pending executions
        'max_instances': 1,  # Only one instance of each job at a time
        'misfire_grace_time': 300  # 5 minutes grace period for misfired jobs
    }
    
    scheduler = AsyncIOScheduler(
        jobstores=jobstores,
        executors=executors,
        job_defaults=job_defaults,
        timezone=settings.timezone
    )
    
    return scheduler


def add_scheduled_jobs():
    """Add all scheduled jobs to the scheduler"""
    try:
        # Parse cron expressions from settings
        scraping_trigger = CronTrigger.from_crontab(settings.scraping_schedule)
        analysis_trigger = CronTrigger.from_crontab(settings.analysis_schedule)
        email_trigger = CronTrigger.from_crontab(settings.email_schedule)
        
        # Add scraping job
        scheduler.add_job(
            scheduled_scraping_task,
            trigger=scraping_trigger,
            id='scraping_job',
            name='Daily Etsy Scraping',
            replace_existing=True
        )
        app_logger.info(f"Scheduled scraping job: {settings.scraping_schedule}")
        
        # Add analysis job
        scheduler.add_job(
            scheduled_analysis_task,
            trigger=analysis_trigger,
            id='analysis_job',
            name='Daily Trend Analysis',
            replace_existing=True
        )
        app_logger.info(f"Scheduled analysis job: {settings.analysis_schedule}")
        
        # Add email job
        scheduler.add_job(
            scheduled_email_task,
            trigger=email_trigger,
            id='email_job',
            name='Daily Email Newsletter',
            replace_existing=True
        )
        app_logger.info(f"Scheduled email job: {settings.email_schedule}")
        
        # Add a health check job every 30 minutes
        scheduler.add_job(
            health_check_task,
            trigger=CronTrigger(minute='*/30'),
            id='health_check_job',
            name='System Health Check',
            replace_existing=True
        )
        app_logger.info("Scheduled health check job: every 30 minutes")
        
    except Exception as e:
        app_logger.error(f"Error adding scheduled jobs: {e}")
        raise


async def health_check_task():
    """Periodic health check task"""
    try:
        from src.models.database import SessionLocal
        from sqlalchemy import text
        
        # Check database connectivity
        db = SessionLocal()
        try:
            db.execute(text("SELECT 1"))
            app_logger.debug("Health check passed - database accessible")
        finally:
            db.close()
            
        # Log scheduler status
        if scheduler and scheduler.running:
            jobs_count = len(scheduler.get_jobs())
            app_logger.debug(f"Health check passed - scheduler running with {jobs_count} jobs")
        else:
            app_logger.warning("Health check warning - scheduler not running")
            
    except Exception as e:
        app_logger.error(f"Health check failed: {e}")


def start_scheduler():
    """Start the scheduler and add jobs"""
    global scheduler
    
    try:
        if scheduler is None:
            scheduler = create_scheduler()
            
        if not scheduler.running:
            # Add all scheduled jobs
            add_scheduled_jobs()
            
            # Start the scheduler
            scheduler.start()
            app_logger.info("Scheduler started successfully")
            
            # Log next job executions
            jobs = scheduler.get_jobs()
            for job in jobs:
                next_run = job.next_run_time
                if next_run:
                    app_logger.info(f"Next execution of '{job.name}': {next_run}")
                    
        else:
            app_logger.info("Scheduler already running")
            
    except Exception as e:
        app_logger.error(f"Failed to start scheduler: {e}")
        raise


def stop_scheduler():
    """Stop the scheduler gracefully"""
    global scheduler
    
    try:
        if scheduler and scheduler.running:
            scheduler.shutdown(wait=True)
            app_logger.info("Scheduler stopped successfully")
        else:
            app_logger.info("Scheduler was not running")
            
    except Exception as e:
        app_logger.error(f"Error stopping scheduler: {e}")


def get_scheduler_status():
    """Get current scheduler status and job information"""
    global scheduler
    
    if not scheduler:
        return {
            "running": False,
            "jobs": [],
            "error": "Scheduler not initialized"
        }
        
    try:
        jobs_info = []
        
        if scheduler.running:
            for job in scheduler.get_jobs():
                job_info = {
                    "id": job.id,
                    "name": job.name,
                    "next_run_time": job.next_run_time.isoformat() if job.next_run_time else None,
                    "trigger": str(job.trigger),
                    "coalesce": job.coalesce,
                    "max_instances": job.max_instances
                }
                jobs_info.append(job_info)
                
        return {
            "running": scheduler.running,
            "timezone": str(scheduler.timezone),
            "jobs_count": len(jobs_info),
            "jobs": jobs_info
        }
        
    except Exception as e:
        app_logger.error(f"Error getting scheduler status: {e}")
        return {
            "running": False,
            "jobs": [],
            "error": str(e)
        }


def reschedule_job(job_id: str, cron_expression: str):
    """Reschedule a specific job with a new cron expression"""
    global scheduler
    
    try:
        if not scheduler or not scheduler.running:
            raise Exception("Scheduler not running")
            
        job = scheduler.get_job(job_id)
        if not job:
            raise Exception(f"Job {job_id} not found")
            
        # Parse and validate cron expression
        new_trigger = CronTrigger.from_crontab(cron_expression)
        
        # Reschedule the job
        scheduler.reschedule_job(job_id, trigger=new_trigger)
        
        app_logger.info(f"Rescheduled job '{job_id}' with new schedule: {cron_expression}")
        
        return {
            "success": True,
            "job_id": job_id,
            "new_schedule": cron_expression,
            "next_run_time": job.next_run_time.isoformat() if job.next_run_time else None
        }
        
    except Exception as e:
        app_logger.error(f"Error rescheduling job {job_id}: {e}")
        return {
            "success": False,
            "error": str(e)
        }


def pause_job(job_id: str):
    """Pause a specific job"""
    global scheduler
    
    try:
        if not scheduler or not scheduler.running:
            raise Exception("Scheduler not running")
            
        scheduler.pause_job(job_id)
        app_logger.info(f"Paused job: {job_id}")
        
        return {"success": True, "job_id": job_id, "status": "paused"}
        
    except Exception as e:
        app_logger.error(f"Error pausing job {job_id}: {e}")
        return {"success": False, "error": str(e)}


def resume_job(job_id: str):
    """Resume a paused job"""
    global scheduler
    
    try:
        if not scheduler or not scheduler.running:
            raise Exception("Scheduler not running")
            
        scheduler.resume_job(job_id)
        app_logger.info(f"Resumed job: {job_id}")
        
        return {"success": True, "job_id": job_id, "status": "resumed"}
        
    except Exception as e:
        app_logger.error(f"Error resuming job {job_id}: {e}")
        return {"success": False, "error": str(e)}


def trigger_job_now(job_id: str):
    """Trigger a job to run immediately"""
    global scheduler
    
    try:
        if not scheduler or not scheduler.running:
            raise Exception("Scheduler not running")
            
        job = scheduler.get_job(job_id)
        if not job:
            raise Exception(f"Job {job_id} not found")
            
        # Run the job immediately
        scheduler.modify_job(job_id, next_run_time=datetime.now())
        
        app_logger.info(f"Triggered job '{job_id}' to run immediately")
        
        return {
            "success": True,
            "job_id": job_id,
            "message": "Job triggered successfully"
        }
        
    except Exception as e:
        app_logger.error(f"Error triggering job {job_id}: {e}")
        return {
            "success": False,
            "error": str(e)
        }