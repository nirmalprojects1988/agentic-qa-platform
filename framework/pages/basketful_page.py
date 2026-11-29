
from framework.pages.base_page import BasePage


class BasketfulPage(BasePage):

    def open(self):
        self.navigate()

    def select_store(self, store_name: str):
        store_card = self.page.locator(
            "a.store-card"
        ).filter(has_text=store_name)

        self.click(store_card)
