"""
Data scheduler for automatically fetching external data at regular intervals.
"""

import threading
import time
import logging
from datetime import datetime, timedelta
import schedule

from .config import Config
from .data_fetcher import fetch_and_save_data

logger = logging.getLogger(__name__)


class DataScheduler:
    """Schedules and manages automatic data fetching."""
    
    def __init__(self, config: Config = None):
        self.config = config or Config()
        self.running = False
        self.thread = None
        self.last_fetch = None
        
    def start(self):
        """Start the data scheduler."""
        if self.running:
            logger.warning("Data scheduler is already running")
            return
        
        self.running = True
        
        # Schedule data fetching
        interval_hours = self.config.DATA_FETCH_INTERVAL_HOURS
        schedule.every(interval_hours).hours.do(self._fetch_data_job)
        
        # Start the scheduler in a separate thread
        self.thread = threading.Thread(target=self._run_scheduler, daemon=True)
        self.thread.start()
        
        logger.info(f"Data scheduler started - fetching data every {interval_hours} hours")
        
        # Fetch data immediately on start
        self._fetch_data_job()
    
    def stop(self):
        """Stop the data scheduler."""
        if not self.running:
            logger.warning("Data scheduler is not running")
            return
        
        self.running = False
        schedule.clear()
        
        if self.thread and self.thread.is_alive():
            self.thread.join(timeout=5)
        
        logger.info("Data scheduler stopped")
    
    def _run_scheduler(self):
        """Run the scheduler loop."""
        while self.running:
            try:
                schedule.run_pending()
                time.sleep(60)  # Check every minute
            except Exception as e:
                logger.error(f"Error in scheduler loop: {e}")
                time.sleep(60)
    
    def _fetch_data_job(self):
        """Job to fetch data from external sources."""
        try:
            logger.info("Starting scheduled data fetch...")
            success = fetch_and_save_data(self.config)
            
            if success:
                self.last_fetch = datetime.utcnow()
                logger.info("Scheduled data fetch completed successfully")
            else:
                logger.error("Scheduled data fetch failed")
                
        except Exception as e:
            logger.error(f"Error in scheduled data fetch: {e}")
    
    def get_status(self) -> dict:
        """Get scheduler status information."""
        return {
            'running': self.running,
            'last_fetch': self.last_fetch.isoformat() if self.last_fetch else None,
            'interval_hours': self.config.DATA_FETCH_INTERVAL_HOURS,
            'next_fetch': self._get_next_fetch_time()
        }
    
    def _get_next_fetch_time(self) -> str:
        """Get the next scheduled fetch time."""
        if not self.running or not self.last_fetch:
            return None
        
        next_fetch = self.last_fetch + timedelta(hours=self.config.DATA_FETCH_INTERVAL_HOURS)
        return next_fetch.isoformat()
    
    def force_fetch(self) -> bool:
        """Force an immediate data fetch."""
        try:
            logger.info("Force fetching data...")
            success = fetch_and_save_data(self.config)
            
            if success:
                self.last_fetch = datetime.utcnow()
                logger.info("Force data fetch completed successfully")
            else:
                logger.error("Force data fetch failed")
            
            return success
            
        except Exception as e:
            logger.error(f"Error in force data fetch: {e}")
            return False


# Global scheduler instance
_scheduler = None


def get_scheduler() -> DataScheduler:
    """Get the global scheduler instance."""
    global _scheduler
    if _scheduler is None:
        _scheduler = DataScheduler()
    return _scheduler


def start_data_scheduler(config: Config = None):
    """Start the global data scheduler."""
    scheduler = get_scheduler()
    scheduler.start()


def stop_data_scheduler():
    """Stop the global data scheduler."""
    global _scheduler
    if _scheduler:
        _scheduler.stop()


def get_scheduler_status() -> dict:
    """Get the status of the global data scheduler."""
    scheduler = get_scheduler()
    return scheduler.get_status()


def force_data_fetch() -> bool:
    """Force an immediate data fetch."""
    scheduler = get_scheduler()
    return scheduler.force_fetch()


if __name__ == "__main__":
    # Test the scheduler
    import sys
    import os
    
    # Add the app directory to the Python path
    sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..'))
    
    from app.config import Config
    
    config = Config()
    scheduler = DataScheduler(config)
    
    print("Starting data scheduler...")
    scheduler.start()
    
    try:
        # Run for a few minutes to test
        time.sleep(300)  # 5 minutes
    except KeyboardInterrupt:
        print("\nStopping scheduler...")
        scheduler.stop()
        print("Scheduler stopped.")
