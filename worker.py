import logging
import os

from dotenv import load_dotenv
from rq import Worker

from task_manager import QUEUE_NAME, create_redis_connection

load_dotenv()

logging.basicConfig(
    level=os.getenv("LOG_LEVEL", "INFO").upper(),
    format="%(asctime)s %(levelname)s %(message)s",
)


def main() -> None:
    connection = create_redis_connection()
    worker = Worker([QUEUE_NAME], connection=connection)
    logging.info('RQ worker is ready for queue "%s"', QUEUE_NAME)
    worker.work(with_scheduler=False)


if __name__ == "__main__":
    main()
