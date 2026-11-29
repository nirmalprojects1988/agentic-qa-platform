
from framework.pages.basketful_page import BasketfulPage


def test_inspect_greenleaf_cart(app_page):
    basketful = BasketfulPage(app_page)

    # Step 1: Open Greenleaf Market
    basketful.open()
    basketful.select_store("Greenleaf Market")

    app_page.wait_for_url("**/store/greenleaf")

    # Step 2: Locate Large Eggs product
    large_eggs = app_page.locator(
        "button.product-open"
    ).filter(
        has=app_page.locator(".product-name").get_by_text(
            "Large Eggs",
            exact=True
        )
    )

    # Step 3: Open product details
    large_eggs.click()

    product_dialog = app_page.locator("dialog.product-dialog")
    product_dialog.wait_for(state="visible")

    # Step 4: Add Large Eggs to cart
    add_button = product_dialog.get_by_role(
        "button",
        name="Add Large Eggs to cart"
    )

    add_button.click()

    # Step 5: Verify quantity stepper
    quantity_stepper = product_dialog.locator(".qty-stepper")
    quantity_stepper.wait_for(state="visible")

    quantity = quantity_stepper.locator("output").inner_text()

    print("\nPRODUCT QUANTITY:")
    print(quantity)

    # Step 6: Inspect cart button
    cart_button = app_page.locator("button.cart-button")

    print("\nCART BUTTON:")
    print(
        cart_button.evaluate(
            "(element) => element.outerHTML"
        )
    )

    # Step 7: Close product dialog
    close_button = product_dialog.get_by_role(
        "button",
        name="Close"
    )

    close_button.click()
    product_dialog.wait_for(state="hidden")

    # Step 8: Open cart
    cart_button.click()

    # Step 9: Inspect visible dialogs
    print("\nVISIBLE DIALOGS AFTER OPENING CART:")

    dialogs = app_page.locator("dialog")

    for index in range(dialogs.count()):
        dialog = dialogs.nth(index)

        if dialog.is_visible():
            print(f"\nDIALOG {index + 1} HTML:")
            print(
                dialog.evaluate(
                    "(element) => element.outerHTML"
                )
            )

    # Step 10: Inspect cart-related elements
    print("\nCART-RELATED ELEMENTS:")

    cart_elements = app_page.locator(
        '[class*="cart"], [id*="cart"]'
    )

    for index in range(cart_elements.count()):
        element = cart_elements.nth(index)

        if element.is_visible():
            print(f"\nELEMENT {index + 1}:")

            print(
                element.evaluate(
                    "(element) => element.outerHTML"
                )
            )

    # Step 11: Print visible page text
    print("\nVISIBLE PAGE TEXT:")
    print(app_page.locator("body").inner_text())
