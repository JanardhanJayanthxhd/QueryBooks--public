from sqlalchemy.orm import Session

from src.interface.job_repo import AbstractJobRepo
from src.models.job import IngestionJob, JobStatus
from src.repository.utility import add_commit_refresh_db


class JobRepository(AbstractJobRepo):
    def __init__(self, session: Session) -> None:
        self.session = session

    def create_ingestion_job(
        self, book_id: int, status: JobStatus
    ) -> IngestionJob:
        ingestion = IngestionJob(book_id=book_id, status=status.value)
        add_commit_refresh_db(object=ingestion, db=self.session)
        return ingestion
