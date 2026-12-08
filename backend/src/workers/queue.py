import procrastinate

from src.core.constants import PROCRASTINATE_CONNECTION

procrastinate_app = procrastinate.App(
    connector=procrastinate.PsycopgConnector(
        conninfo=PROCRASTINATE_CONNECTION
    )
)
