import asyncio
from unittest.mock import AsyncMock, MagicMock

from scraper.police_tools.scrape_police_articles import PoliceArticlesScraper
from utils.get_file_type import detect_file_category, detect_file_metadata


def test_detects_bmp_as_image_with_bmp_extension():
    metadata = detect_file_metadata(b'BM' + bytes(30), 'photo.png')

    assert metadata.file_type == 'image'
    assert metadata.extension == '.bmp'
    assert detect_file_category(b'BM' + bytes(30)) == 'image'


def test_detects_raw_h264_video():
    metadata = detect_file_metadata(b'\x00\x00\x00\x01\x67\x4d' + bytes(30), 'clip.mp4')

    assert metadata.file_type == 'video'
    assert metadata.extension == '.h264'


def test_detects_asf_wmv_video():
    asf_header = bytes.fromhex('3026b2758e66cf11a6d900aa0062ce6c')
    metadata = detect_file_metadata(asf_header + bytes(30), 'clip.mp4')

    assert metadata.file_type == 'video'
    assert metadata.extension == '.wmv'


def test_falls_back_to_extension_for_unrecognized_video_header():
    metadata = detect_file_metadata(b'IMKH' + bytes(30), 'clip.mp4')

    assert metadata.file_type == 'video'
    assert metadata.extension == '.mp4'


def test_download_file_saves_with_detected_extension(tmp_path, monkeypatch):
    monkeypatch.setattr('scraper.police_tools.scrape_police_articles.FILES_DIR', tmp_path)

    scraper = PoliceArticlesScraper.__new__(PoliceArticlesScraper)
    scraper.logger = MagicMock()
    scraper.stats = MagicMock()
    scraper.fetch = AsyncMock(return_value=b'BM' + bytes(30))

    article_dir = tmp_path / 'article'
    article_dir.mkdir()

    rel_path, file_type = asyncio.run(
        scraper.download_file(
            'https://policie.gov.cz/image.aspx',
            '0_fake.png',
            'article',
        )
    )

    assert rel_path == 'article/0_fake.bmp'
    assert file_type == 'image'
    assert (article_dir / '0_fake.bmp').read_bytes() == b'BM' + bytes(30)
