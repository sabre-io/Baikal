import mechanicalsoup
from lib.backends import Backend
from lib.helpers import (
    setup_admin_password,
    follow_link_containing, find_and_follow_row_link,
    dav_request,
)

XSS_PAYLOAD = '<script>alert("xss")</script>'

def create_test_user(browser: mechanicalsoup.StatefulBrowser, username="abuser", displayname="Test User"):
    follow_link_containing(browser, "users and resources")
    follow_link_containing(browser, "add user")
    browser.select_form("form")
    browser["data[username]"] = username
    browser["data[displayname]"] = displayname
    browser["data[email]"] = "user@example.com"
    browser["data[password]"] = "password123"
    browser["data[passwordconfirm]"] = "password123"
    browser.submit_selected()

def navigate_to_user_addressbooks(browser: mechanicalsoup.StatefulBrowser, row_text="abuser"):
    follow_link_containing(browser, "users and resources")
    find_and_follow_row_link(browser, row_text, "address books")

def navigate_to_user_calendars(browser: mechanicalsoup.StatefulBrowser, row_text="abuser"):
    follow_link_containing(browser, "users and resources")
    find_and_follow_row_link(browser, row_text, "calendars")

def create_test_addressbook(browser: mechanicalsoup.StatefulBrowser, displayname="Test Address Book"):
    navigate_to_user_addressbooks(browser)
    follow_link_containing(browser, "add address book")
    browser.select_form("form")
    browser["data[uri]"] = "test-addressbook"
    browser["data[displayname]"] = displayname
    browser["data[description]"] = "A test address book"
    browser.submit_selected()

def create_test_calendar(browser: mechanicalsoup.StatefulBrowser, displayname="Test Calendar"):
    navigate_to_user_calendars(browser)
    follow_link_containing(browser, "add calendar")
    browser.select_form("form")
    browser["data[uri]"] = "test-calendar"
    browser["data[displayname]"] = displayname
    browser["data[description]"] = "A test calendar"
    browser.submit_selected()

def assert_payload_escaped(browser: mechanicalsoup.StatefulBrowser, context):
    raw_html = str(browser.get_current_page())
    assert XSS_PAYLOAD not in raw_html, f"XSS payload was reflected without HTML-escaping ({context})"

def test_addressbook_displayname_xss_is_escaped_on_create(browser: mechanicalsoup.StatefulBrowser, backend: Backend):
    backend.install(browser)
    create_test_user(browser)

    create_test_addressbook(browser, displayname=XSS_PAYLOAD)
    # The edit form is shown right after creation, including the "has been created" notice.
    assert_payload_escaped(browser, "address book creation notice/edit form")

    # Confirm the payload is still escaped when the address book list is rendered.
    navigate_to_user_addressbooks(browser)
    assert_payload_escaped(browser, "address book list")

def test_addressbook_displayname_xss_is_escaped_on_edit(browser: mechanicalsoup.StatefulBrowser, backend: Backend):
    backend.install(browser)
    create_test_user(browser)
    create_test_addressbook(browser)

    # The edit form is shown right after creation; update the display name to the payload.
    browser.select_form("form")
    browser["data[displayname]"] = XSS_PAYLOAD
    browser.submit_selected()
    # This triggers the "Changes ... have been saved" notice and the "Editing ..." title.
    assert_payload_escaped(browser, "address book edit notice/title")

    navigate_to_user_addressbooks(browser)
    assert_payload_escaped(browser, "address book list after edit")

def test_calendar_displayname_xss_is_escaped_on_create(browser: mechanicalsoup.StatefulBrowser, backend: Backend):
    backend.install(browser)
    create_test_user(browser)

    create_test_calendar(browser, displayname=XSS_PAYLOAD)
    assert_payload_escaped(browser, "calendar creation notice/edit form")

    navigate_to_user_calendars(browser)
    assert_payload_escaped(browser, "calendar list")

def test_calendar_displayname_xss_is_escaped_on_edit(browser: mechanicalsoup.StatefulBrowser, backend: Backend):
    backend.install(browser)
    create_test_user(browser)
    create_test_calendar(browser)

    browser.select_form("form")
    browser["data[displayname]"] = XSS_PAYLOAD
    browser.submit_selected()
    assert_payload_escaped(browser, "calendar edit notice/title")

    navigate_to_user_calendars(browser)
    assert_payload_escaped(browser, "calendar list after edit")

def test_user_username_xss_is_escaped_on_create(browser: mechanicalsoup.StatefulBrowser, backend: Backend):
    backend.install(browser)
    create_test_user(browser, username=XSS_PAYLOAD, displayname="XSS User")
    # Username is the User model's LABELFIELD, used in the "has been created" notice.
    assert_payload_escaped(browser, "user creation notice/edit form")

    follow_link_containing(browser, "users and resources")
    assert_payload_escaped(browser, "user list")

def test_user_displayname_xss_is_escaped(browser: mechanicalsoup.StatefulBrowser, backend: Backend):
    backend.install(browser)
    create_test_user(browser, username="dnuser", displayname=XSS_PAYLOAD)
    assert_payload_escaped(browser, "user creation notice/edit form")

    follow_link_containing(browser, "users and resources")
    assert_payload_escaped(browser, "user list")

def test_install_sqlite_path_xss_is_escaped(browser: mechanicalsoup.StatefulBrowser, backend: Backend):
    setup_admin_password(browser)
    page = browser.get_current_page()
    assert "baïkal database setup" in page.text.lower()

    browser.select_form("form")
    browser["data[sqlite_file]"] = f"/nonexistent_dir_{XSS_PAYLOAD}/db.sqlite"
    browser.submit_selected()

    page = browser.get_current_page()
    assert "not writable" in page.text.lower()
    assert_payload_escaped(browser, "sqlite path validation error during install")

def test_settings_sqlite_path_xss_is_escaped(browser: mechanicalsoup.StatefulBrowser, backend: Backend):
    backend.install(browser)

    follow_link_containing(browser, "database settings")
    browser.select_form("form")
    browser["data[sqlite_file]"] = f"/nonexistent_dir_{XSS_PAYLOAD}/db.sqlite"
    browser.submit_selected()

    page = browser.get_current_page()
    assert "not writable" in page.text.lower()
    assert_payload_escaped(browser, "sqlite path validation error in settings")

DAV_URI = 'cal"x<y>&z'

def assert_setup_info_contains(browser: mechanicalsoup.StatefulBrowser, uri):
    contents = [span["data-bs-content"] for span in browser.get_current_page().select("span.popover-hover")]
    assert any(uri in c for c in contents), f"URI '{uri}' was not HTML-escaped in the setup info"

def test_calendar_uri_is_escaped(browser: mechanicalsoup.StatefulBrowser, backend: Backend):
    backend.install(browser)
    create_test_user(browser, username="davuser")

    body = ('<c:mkcalendar xmlns:d="DAV:" xmlns:c="urn:ietf:params:xml:ns:caldav"><d:set><d:prop>'
            '<d:displayname>Planning</d:displayname></d:prop></d:set></c:mkcalendar>')
    resp = dav_request("MKCALENDAR", f"calendars/davuser/{DAV_URI}/", "davuser", "password123", body)
    assert resp.status_code == 201, f"MKCALENDAR failed: {resp.status_code} {resp.text}"

    navigate_to_user_calendars(browser, "davuser")
    assert_setup_info_contains(browser, f"/calendars/davuser/{DAV_URI}/")

def test_addressbook_uri_is_escaped(browser: mechanicalsoup.StatefulBrowser, backend: Backend):
    backend.install(browser)
    create_test_user(browser, username="davuser")

    body = ('<d:mkcol xmlns:d="DAV:" xmlns:card="urn:ietf:params:xml:ns:carddav"><d:set><d:prop>'
            '<d:resourcetype><d:collection/><card:addressbook/></d:resourcetype>'
            '<d:displayname>Planning</d:displayname></d:prop></d:set></d:mkcol>')
    resp = dav_request("MKCOL", f"addressbooks/davuser/{DAV_URI}/", "davuser", "password123", body)
    assert resp.status_code == 201, f"MKCOL failed: {resp.status_code} {resp.text}"

    navigate_to_user_addressbooks(browser, "davuser")
    assert_setup_info_contains(browser, f"/addressbooks/davuser/{DAV_URI}/")
