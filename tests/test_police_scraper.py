import asyncio

from scraper.police_tools.scrape_police_articles import PoliceArticlesScraper
from tests.police_academy.test_data import SOUND_URLS, VIDEO_URLS


RUNNING_TEST = "sounds"

class TestPoliceArticleScraper(PoliceArticlesScraper):
    def __init__(self):
        super().__init__()
        self.test_type = RUNNING_TEST
        self.test_urls_lists: dict[str, list] = {}
        self._load_test_urls()

    def _load_test_urls(self):
        self.test_urls_lists["sounds"] = SOUND_URLS
        self.test_urls_lists["imgs_and_videos"] = VIDEO_URLS

    def load_result_urls(self) -> set[str]:
        """ Overwrite the parent function and return a list of urls for the current test."""
        return set(self.test_urls_lists[self.test_type])

    async def run_sound_tests(self):
        await self.run()


async def police_test_scrape():
    try:
        async with TestPoliceArticleScraper() as tp:
            await tp.run()
    except Exception as e:
        print(f"Error testing: {e}")

if __name__ == '__main__':
    asyncio.run(police_test_scrape())