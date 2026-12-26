"""Error Docker answered a request with."""

from .api_client_error import DockerMonitorApiClientError


class DockerMonitorApiClientResponseError(DockerMonitorApiClientError):
    """Exception to indicate that Docker, or a proxy in front of it, said no."""
