import pytest

from custom_components.docker_monitor.connection import DockerMonitorDockerHost


@pytest.mark.parametrize(
    ("address", "url"),
    [
        ("/var/run/docker.sock", "unix:///var/run/docker.sock"),
        ("  /var/run/docker.sock ", "unix:///var/run/docker.sock"),
        ("unix:///run/docker.sock", "unix:///run/docker.sock"),
        ("tcp://192.168.1.10:2375", "tcp://192.168.1.10:2375"),
        ("TCP://192.168.1.10:2375", "tcp://192.168.1.10:2375"),
    ],
)
def test_url_is_normalized(address, url):
    assert DockerMonitorDockerHost(address).url == url


def test_path_and_url_share_unique_id():
    assert (
        DockerMonitorDockerHost("/var/run/docker.sock").unique_id
        == DockerMonitorDockerHost("unix:///var/run/docker.sock").unique_id
        == "unix_var_run_docker_sock"
    )


@pytest.mark.parametrize(
    "address",
    [
        "/var/run/docker.sock",
        "unix:///var/run/docker.sock",
        "tcp://192.168.1.10:2375",
        "http://docker.local:2375",
        "https://docker.local:2376",
    ],
)
def test_supported_addresses(address):
    assert DockerMonitorDockerHost(address).is_supported


@pytest.mark.parametrize(
    "address",
    [
        "",
        "docker.local:2375",
        "ssh://user@192.168.1.10",
        "npipe:////./pipe/docker_engine",
        "tcp://",
        "unix://",
        "tcp://docker.example:abc",
        "tcp://docker.example:99999",
        "tcp://[::1",
    ],
)
def test_unsupported_addresses(address):
    assert not DockerMonitorDockerHost(address).is_supported
