"""Parser of an image reference."""

from ...models import DockerMonitorImage

_DEFAULT_TAG = "latest"
_IMAGE_ID_PREFIX = "sha256:"


def parse_image(reference: str) -> DockerMonitorImage:
    """
    Split an image reference such as ``ghcr.io:443/owner/app:1.2@sha256:…``.

    A colon only separates the tag when it follows the last slash, since a
    registry may carry a port. A reference without a tag means ``latest``, unless
    it is pinned to a digest or is a bare image id.
    """
    if reference.startswith(_IMAGE_ID_PREFIX):
        return DockerMonitorImage(reference=reference, repository=reference, tag=None)
    name, _, digest = reference.partition("@")
    repository, separator, tag = name.rpartition(":")
    if not separator or "/" in tag:
        repository, tag = name, "" if digest else _DEFAULT_TAG
    return DockerMonitorImage(
        reference=reference, repository=repository, tag=tag or None
    )
