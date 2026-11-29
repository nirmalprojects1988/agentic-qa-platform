# Generated scenario: SCRUM-5-TS-001 | Test: test_add_new_product_to_cart
import pytest
from framework.pages.basketful_page import BasketfulPage
from framework.pages.store_page import StorePage
from framework.pages.cart_page import CartPage

def test_add_new_product_to_cart(app_page):
    basketful = BasketfulPage(app_page)
    store = StorePage(app_page)
    cart = CartPage(app_page)

    basketful.open()
    basketful.select_store("Greenleaf Market")
    app_page.wait_for_url("**/store/greenleaf")

    product_name = "Large Eggs"
    unit_price = store.get_product_price(product_name)

    store.open_product(product_name)
    store.add_to_cart(product_name)

    cart.open_cart()

    assert cart.get_item_quantity(product_name) == 1
    assert cart.get_item_total(product_name) == unit_price
    assert cart.get_cart_total() == unit_price

# Generated scenario: SCRUM-5-TS-002 | Test: test_increase_product_quantity_in_cart
import pytest
from framework.pages.basketful_page import BasketfulPage
from framework.pages.store_page import StorePage
from framework.pages.cart_page import CartPage

def test_increase_product_quantity_in_cart(app_page):
    basketful = BasketfulPage(app_page)
    store = StorePage(app_page)
    cart = CartPage(app_page)

    basketful.open()
    basketful.select_store("Greenleaf Market")
    app_page.wait_for_url("**/store/greenleaf")

    product_name = "Large Eggs"
    store.open_product(product_name)
    store.add_to_cart(product_name)

    cart.open_cart()
    assert cart.get_item_quantity(product_name) == 1

    cart.increase_item_quantity(product_name)

    assert cart.get_item_quantity(product_name) == 2
    assert cart.get_item_total(product_name) == "$7.98"
    assert cart.get_cart_total() == "$7.98"
