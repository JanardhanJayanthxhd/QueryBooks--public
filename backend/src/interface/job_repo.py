from abc import ABC, abstractmethod

from src.models.job import IngestionJob, JobStatus


class AbstractJobRepo(ABC):
    @abstractmethod
    def create_ingestion_job(
        self, book_id: int, status: JobStatus
    ) -> IngestionJob:
        pass
