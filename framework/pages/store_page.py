
from playwright.sync_api import Locator

from framework.pages.base_page import BasePage


class StorePage(BasePage):

    def get_product(self, product_name: str) -> Locator:
        return self.page.locator(
            "button.product-open"
        ).filter(
            has=self.page.locator(".product-name").get_by_text(
                product_name,
                exact=True
            )
        )

    def get_product_price(self, product_name: str) -> str:
        product = self.get_product(product_name)
        return product.locator(".price").inner_text()

    def get_product_stock_status(self, product_name: str) -> str:
        product = self.get_product(product_name)
        return product.locator(".stock").inner_text()

    def open_product(self, product_name: str):
        product = self.get_product(product_name)
        product.click()

        product_dialog = self.page.locator(
            "dialog.product-dialog"
        )

        product_dialog.wait_for(state="visible")

    def add_to_cart(self, product_name: str):
        product_dialog = self.page.locator(
            "dialog.product-dialog"
        )

        product_dialog.wait_for(state="visible")

        add_button = product_dialog.get_by_role(
            "button",
            name=f"Add {product_name} to cart"
        )

        add_button.click()

        quantity_stepper = product_dialog.locator(
            ".qty-stepper"
        )

        quantity_stepper.wait_for(state="visible")

        # Close product dialog so it doesn't block cart interaction.
        product_dialog.get_by_role(
            "button",
            name="Close"
        ).click()

        product_dialog.wait_for(state="hidden")
