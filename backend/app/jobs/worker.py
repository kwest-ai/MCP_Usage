"""
RQ Worker bootstrap for background task execution.
This module starts and configures RQ workers to process jobs.
"""

import sys
import signal
from rq import Worker
from typing import List

from app.jobs.queue import get_redis_connection, get_queue
from app.telemetry.logging import get_logger, setup_logging
from app.utils.config import get_settings

logger = get_logger(__name__)


class QAWorker:
    """Custom RQ worker with enhanced logging and error handling."""
    
    def __init__(self, queues: List[str] = None):
        if queues is None:
            queues = ["default", "high", "low"]
        
        self.settings = get_settings()
        self.redis_conn = get_redis_connection()
        self.queues = [get_queue(name) for name in queues]
        
        self.worker = Worker(
            self.queues,
            connection=self.redis_conn,
            name=f"qa-worker-{self.settings.app_env}"
        )
        
        # Setup signal handlers
        signal.signal(signal.SIGTERM, self._signal_handler)
        signal.signal(signal.SIGINT, self._signal_handler)
        
        logger.info("Worker initialized",
                   queues=queues,
                   worker_name=self.worker.name)
    
    def _signal_handler(self, signum, frame):
        """Handle shutdown signals gracefully."""
        logger.info("Received shutdown signal",
                   signal=signum,
                   worker=self.worker.name)
        self.worker.request_stop()
    
    def start(self):
        """Start the worker and begin processing jobs."""
        logger.info("Starting worker",
                   worker_name=self.worker.name,
                   queues=[q.name for q in self.queues])
        
        try:
            # Set up job callbacks
            self.worker.push_exc_handler(self._job_exception_handler)
            
            # Start processing
            self.worker.work(
                with_scheduler=True,
                logging_level="INFO"
            )
        except KeyboardInterrupt:
            logger.info("Worker stopped by user")
        except Exception as e:
            logger.error("Worker crashed", error=str(e))
            raise
        finally:
            logger.info("Worker shutdown complete")
    
    def _job_exception_handler(self, job, exc_type, exc_value, traceback):
        """Handle job exceptions with enhanced logging."""
        logger.error("Job failed",
                    job_id=job.id,
                    job_func=job.func_name,
                    exc_type=exc_type.__name__,
                    error=str(exc_value))
        
        # You could add additional error handling here, such as:
        # - Sending notifications
        # - Recording metrics
        # - Updating external systems
        
        return False  # Don't suppress the exception


def create_worker(queues: List[str] = None) -> QAWorker:
    """Create a new QA worker instance."""
    return QAWorker(queues)


def main():
    """Main entry point for the worker process."""
    # Setup logging first
    setup_logging()
    
    logger.info("QA Test Execution Worker starting up")
    
    # Parse command line arguments for queue selection
    queues = ["default"]
    if len(sys.argv) > 1:
        queues = sys.argv[1].split(",")
    
    try:
        worker = create_worker(queues)
        worker.start()
    except Exception as e:
        logger.error("Failed to start worker", error=str(e))
        sys.exit(1)


if __name__ == "__main__":
    main()