from src.interface.job_repo import AbstractJobRepo
from src.interface.job_service import AbstractJobService
from src.models.job import IngestionJob, JobStatus


class JobService(AbstractJobService):
    def __init__(self, job_repo: AbstractJobRepo) -> None:
        self.job_repo = job_repo

    def create_new_job(self, book_id: int, status: JobStatus) -> IngestionJob:
        return self.job_repo.create_ingestion_job(book_id=book_id, status=status)
