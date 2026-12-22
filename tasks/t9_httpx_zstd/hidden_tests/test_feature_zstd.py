import httpx
import pytest
import zstandard


class SplitStream(httpx.SyncByteStream):
    def __init__(self, chunks):
        self.chunks = chunks

    def __iter__(self):
        yield from self.chunks


def zstd_response(**kwargs):
    return httpx.Response(200, headers={"Content-Encoding": "zstd"}, **kwargs)


def test_default_request_advertises_zstd():
    with httpx.Client(trust_env=False) as client:
        encodings = client.build_request("GET", "https://example.org").headers["accept-encoding"]
    assert "zstd" in encodings.replace(" ", "").split(",")


def test_decodes_concatenated_frames():
    compressor = zstandard.ZstdCompressor()
    encoded = compressor.compress(b"first frame") + compressor.compress(b"second frame")
    assert zstd_response(content=encoded).content == b"first framesecond frame"


def test_decodes_frame_split_across_chunks():
    body = b"transport chunks do not align with zstd frames"
    encoded = zstandard.ZstdCompressor().compress(body)
    stream = SplitStream([encoded[:3], encoded[3:9], encoded[9:]])
    assert zstd_response(stream=stream).read() == body


def test_decodes_concatenated_frames_in_separate_chunks():
    compressor = zstandard.ZstdCompressor()
    first = compressor.compress(b"first frame")
    second = compressor.compress(b"second frame")
    stream = SplitStream([first, second[:3], second[3:]])
    assert zstd_response(stream=stream).read() == b"first framesecond frame"


@pytest.mark.parametrize("body", [b"invalid frame", zstandard.ZstdCompressor().compress(b"body")[:-1]])
def test_reports_corrupt_or_truncated_frame(body):
    with pytest.raises(httpx.DecodingError):
        zstd_response(content=body)
