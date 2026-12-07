import mechanicalsoup
from lib.backends import Backend
from lib.helpers import BASE_URL

def test_failed_login_does_not_show_password(browser: mechanicalsoup.StatefulBrowser, backend: Backend):
    backend.install(browser)
    browser.session.cookies.clear()

    browser.open(BASE_URL + "admin/")
    browser.select_form("form")
    browser["login"] = "admin"
    browser["password"] = "wrong-password-123"
    browser.submit_selected()

    page = browser.get_current_page()
    assert "authentication error" in page.text.lower()
    assert "wrong-password-123" not in str(page)
