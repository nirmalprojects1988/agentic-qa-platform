
from playwright.sync_api import expect

from framework.pages.base_page import BasePage


class CartPage(BasePage):

    def __init__(self, page):
        super().__init__(page)
        self.cart_button = page.locator("button.cart-button")
        self.cart_dialog = page.locator("dialog.cart-drawer")

    def open_cart(self):
        self.cart_button.click()
        self.cart_dialog.wait_for(state="visible")

    def close_cart(self):
        self.cart_dialog.get_by_role(
            "button",
            name="Close cart"
        ).click()

        self.cart_dialog.wait_for(state="hidden")

    def get_cart_item(self, product_name: str):
        return self.cart_dialog.locator(
            "li.cart-line"
        ).filter(
            has_text=product_name
        )

    def get_item_quantity(self, product_name: str) -> int:
        item = self.get_cart_item(product_name)
        quantity = item.locator(".qty-stepper output")

        expect(quantity).to_be_visible()

        return int(quantity.inner_text())

    def increase_item_quantity(self, product_name: str):
        item = self.get_cart_item(product_name)
        quantity = item.locator(".qty-stepper output")

        previous_quantity = int(quantity.inner_text())

        increase_button = item.get_by_role(
            "button",
            name=f"Increase {product_name} quantity"
        )

        increase_button.click()

        expect(quantity).to_have_text(str(previous_quantity + 1))

    def get_item_total(self, product_name: str) -> str:
        item = self.get_cart_item(product_name)

        return item.locator(".cart-line-total").inner_text()

    def get_cart_total(self) -> str:
        return self.cart_dialog.locator(
            ".cart-footer .button-amount"
        ).inner_text()
