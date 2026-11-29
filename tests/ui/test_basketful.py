import pytest
from framework.pages.basketful_page import BasketfulPage


@pytest.mark.smoke
def test_basketful_application_launch(app_page):

    basketful = BasketfulPage(app_page)
    basketful.open()
    

    assert "shopping-webmcp-demo.netlify.app" in basketful.get_current_url()