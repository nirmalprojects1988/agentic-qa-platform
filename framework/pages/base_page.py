
from playwright.sync_api import Page, Locator, expect
from config.settings import Settings


class BasePage:

    def __init__(self, page: Page):
        self.page = page

    def navigate(self, path: str = ""):
        url = f"{Settings.BASE_URL.rstrip('/')}/{path.lstrip('/')}"
        self.page.goto(url)

    def get_title(self) -> str:
        return self.page.title()

    def get_current_url(self) -> str:
        return self.page.url

    def click(self, locator: Locator):
        locator.click()

    def fill(self, locator: Locator, value: str):
        locator.fill(value)

    def get_text(self, locator: Locator) -> str:
        return locator.inner_text()

    def is_visible(self, locator: Locator) -> bool:
        return locator.is_visible()

    def wait_for_element(self, locator: Locator):
        locator.wait_for(state="visible")
