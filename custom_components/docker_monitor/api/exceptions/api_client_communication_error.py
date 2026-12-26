"""Communication error raised by the API client."""

from .api_client_error import DockerMonitorApiClientError


class DockerMonitorApiClientCommunicationError(
    DockerMonitorApiClientError,
):
    """Exception to indicate a communication error."""
