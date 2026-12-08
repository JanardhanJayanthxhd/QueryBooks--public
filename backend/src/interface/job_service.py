from abc import ABC, abstractmethod

from src.models.job import IngestionJob, JobStatus


class AbstractJobService(ABC):
    @abstractmethod
    def create_new_job(self, book_id: int, status: JobStatus) -> IngestionJob:
        pass
