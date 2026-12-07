import mechanicalsoup
from lib.backends import Backend
from lib.helpers import BASE_URL, ADMIN_PASSWORD, follow_link_containing, assert_dashboard

def session_id(browser: mechanicalsoup.StatefulBrowser):
    return browser.session.cookies.get("PHPSESSID")

def login(browser: mechanicalsoup.StatefulBrowser):
    browser.select_form("form")
    browser["login"] = "admin"
    browser["password"] = ADMIN_PASSWORD
    browser.submit_selected()

def is_logged_in(session_id):
    other = mechanicalsoup.StatefulBrowser()
    other.session.cookies.set("PHPSESSID", session_id)
    other.open(BASE_URL + "admin/")
    return "logout" in other.get_current_page().text.lower()

def test_login_changes_session_id(browser: mechanicalsoup.StatefulBrowser, backend: Backend):
    backend.install(browser)
    follow_link_containing(browser, "logout")

    before_login = session_id(browser)
    login(browser)
    assert_dashboard(browser)
    assert session_id(browser) != before_login
    assert not is_logged_in(before_login)

def test_logout_changes_session_id(browser: mechanicalsoup.StatefulBrowser, backend: Backend):
    backend.install(browser)
    logged_in = session_id(browser)

    follow_link_containing(browser, "logout")
    assert session_id(browser) != logged_in
    assert not is_logged_in(logged_in)
