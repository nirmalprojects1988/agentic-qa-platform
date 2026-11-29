
import pytest
from framework.pages.basketful_page import BasketfulPage


@pytest.mark.smoke
def test_select_greenleaf_store(app_page):

    basketful = BasketfulPage(app_page)
    basketful.open()

    heading = app_page.get_by_role(
        "heading",
        name="Choose your store"
    )

    basketful.wait_for_element(heading)
    assert basketful.is_visible(heading)

    assert basketful.get_title() == "Basketful · Groceries, delivered"

    basketful.select_store("Greenleaf Market")

    app_page.wait_for_url("**/store/greenleaf")

    assert app_page.url.endswith("/store/greenleaf")
