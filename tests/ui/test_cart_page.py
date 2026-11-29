
from framework.pages.basketful_page import BasketfulPage
from framework.pages.cart_page import CartPage
from framework.pages.store_page import StorePage


def test_cart_page_operations(app_page):
    basketful = BasketfulPage(app_page)
    store = StorePage(app_page)
    cart = CartPage(app_page)

    # Open Greenleaf Market
    basketful.open()
    basketful.select_store("Greenleaf Market")

    app_page.wait_for_url("**/store/greenleaf")

    # Add Large Eggs
    store.open_product("Large Eggs")
    store.add_to_cart("Large Eggs")

    # Open cart
    cart.open_cart()

    # Verify initial quantity and price
    assert cart.get_item_quantity("Large Eggs") == 1
    assert cart.get_item_total("Large Eggs") == "$3.99"
    assert cart.get_cart_total() == "$3.99"

    # Increase quantity
    cart.increase_item_quantity("Large Eggs")

    # Verify updated quantity and totals
    assert cart.get_item_quantity("Large Eggs") == 2
    assert cart.get_item_total("Large Eggs") == "$7.98"
    assert cart.get_cart_total() == "$7.98"
