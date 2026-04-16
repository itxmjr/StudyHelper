import time
import logging
import signal
import sys
from typing import Optional
import config
from pipeline import Pipeline

logging.basicConfig(level=logging.INFO, format="%(asctime)s - %(levelname)s - %(message)s")
logger = logging.getLogger(__name__)


class Scheduler:
    def __init__(self, interval_seconds: Optional[int] = None):
        self.interval = interval_seconds or config.POLL_INTERVAL_SECONDS
        self.pipeline = Pipeline()
        self.running = False

    def start(self):
        self.running = True
        logger.info(f"Starting scheduler with {self.interval}s interval")

        signal.signal(signal.SIGINT, self._handle_shutdown)
        signal.signal(signal.SIGTERM, self._handle_shutdown)
        signal.signal(signal.SIGHUP, self._handle_shutdown)

        while self.running:
            try:
                self.pipeline.email_client.connect()
                results = self.pipeline.run()
                for r in results:
                    status = "OK" if r.success else f"FAILED: {r.error}"
                    logger.info(f"Email from {r.email.sender}: {status}")
                self.pipeline.email_client.disconnect()
            except Exception as e:
                logger.error(f"Pipeline error: {e}")

            if self.running:
                time.sleep(self.interval)

        logger.info("Scheduler stopped")

    def _handle_shutdown(self, signum, frame):
        logger.info("Shutdown signal received")
        self.running = False

    def stop(self):
        self.running = False


if __name__ == "__main__":
    import argparse
    parser = argparse.ArgumentParser()
    parser.add_argument("--interval", type=int, default=config.POLL_INTERVAL_SECONDS,
                        help="Poll interval in seconds")
    parser.add_argument("--once", action="store_true",
                        help="Run once and exit")
    parser.add_argument("--stop", action="store_true",
                        help="Stop running scheduler")
    args = parser.parse_args()

    if args.stop:
        import os
        pid_file = "/tmp/studyhelper.pid"
        if os.path.exists(pid_file):
            with open(pid_file) as f:
                pid = int(f.read().strip())
            try:
                os.kill(pid, signal.SIGTERM)
                print(f"Killed process {pid}")
            except ProcessLookupError:
                print(f"Process {pid} not found")
                os.remove(pid_file)
        else:
            print("No pid file found")
    elif args.once:
        pipeline = Pipeline()
        try:
            pipeline.email_client.connect()
            results = pipeline.run()
            logger.info(f"Processed {len(results)} emails")
            for r in results:
                status = "OK" if r.success else f"FAILED: {r.error}"
                logger.info(f"  {r.email.sender}: {status}")
        finally:
            pipeline.email_client.disconnect()
    else:
        import os
        pid_file = "/tmp/studyhelper.pid"
        with open(pid_file, "w") as f:
            f.write(str(os.getpid()))
        scheduler = Scheduler(interval_seconds=args.interval)
        scheduler.start()
        os.remove(pid_file)