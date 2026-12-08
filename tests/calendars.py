import mechanicalsoup
from lib.backends import Backend
from lib.helpers import (
    follow_link_containing, follow_meta_redirect, find_and_follow_row_link,
)

def create_test_user(browser: mechanicalsoup.StatefulBrowser):
    follow_link_containing(browser, "users and resources")
    follow_link_containing(browser, "add user")
    browser.select_form("form")
    browser["data[username]"] = "caluser"
    browser["data[displayname]"] = "Calendar User"
    browser["data[email]"] = "caluser@example.com"
    browser["data[password]"] = "password123"
    browser["data[passwordconfirm]"] = "password123"
    browser.submit_selected()

def navigate_to_user_calendars(browser: mechanicalsoup.StatefulBrowser):
    follow_link_containing(browser, "users and resources")
    find_and_follow_row_link(browser, "caluser", "calendars")

def create_test_calendar(browser: mechanicalsoup.StatefulBrowser):
    navigate_to_user_calendars(browser)
    follow_link_containing(browser, "add calendar")
    browser.select_form("form")
    browser["data[uri]"] = "test-calendar"
    browser["data[displayname]"] = "Test Calendar"
    browser["data[description]"] = "A test calendar"
    browser.submit_selected()

def test_calendar_create(browser: mechanicalsoup.StatefulBrowser, backend: Backend):
    backend.install(browser)
    create_test_user(browser)

    navigate_to_user_calendars(browser)
    page = browser.get_current_page()
    assert "calendars" in page.text.lower()
    assert "caluser" in page.text.lower()
    assert "default calendar" in page.text.lower()

    follow_link_containing(browser, "add calendar")
    browser.select_form("form")
    browser["data[uri]"] = "test-calendar"
    browser["data[displayname]"] = "Test Calendar"
    browser["data[description]"] = "A test calendar"
    browser.submit_selected()

    page = browser.get_current_page()
    assert "test calendar" in page.text.lower()

def test_calendar_create_invalid_uri(browser: mechanicalsoup.StatefulBrowser, backend: Backend):
    backend.install(browser)
    create_test_user(browser)

    navigate_to_user_calendars(browser)
    follow_link_containing(browser, "add calendar")
    browser.select_form("form")
    browser["data[uri]"] = "Invalid URI!"
    browser["data[displayname]"] = "Test Calendar"
    browser.submit_selected()

    page = browser.get_current_page()
    assert "validation error" in page.text.lower()
    assert "is not valid" in page.text.lower()

def test_calendar_create_missing_displayname(browser: mechanicalsoup.StatefulBrowser, backend: Backend):
    backend.install(browser)
    create_test_user(browser)

    navigate_to_user_calendars(browser)
    follow_link_containing(browser, "add calendar")
    browser.select_form("form")
    browser["data[uri]"] = "test-calendar"
    browser["data[displayname]"] = ""
    browser.submit_selected()

    page = browser.get_current_page()
    assert "validation error" in page.text.lower()
    assert "display name" in page.text.lower()
    assert "is required" in page.text.lower()

def test_calendar_edit(browser: mechanicalsoup.StatefulBrowser, backend: Backend):
    backend.install(browser)
    create_test_user(browser)
    create_test_calendar(browser)

    # The edit form is shown right after creation; update the display name
    browser.select_form("form")
    browser["data[displayname]"] = "Test Calendar Updated"
    browser["data[description]"] = "Updated description"
    browser.submit_selected()

    page = browser.get_current_page()
    assert "test calendar updated" in page.text.lower()

def test_calendar_delete(browser: mechanicalsoup.StatefulBrowser, backend: Backend):
    backend.install(browser)
    create_test_user(browser)
    create_test_calendar(browser)

    navigate_to_user_calendars(browser)
    find_and_follow_row_link(browser, "test calendar", "delete")
    browser.select_form("#message form")
    browser.submit_selected()
    follow_meta_redirect(browser)

    page = browser.get_current_page()
    assert "test calendar" not in page.text.lower()

def set_checkbox(form, name, checked):
    box = form.find("input", {"name": f"data[{name}]"})
    assert box is not None, f"no checkbox for '{name}' in form"
    if checked:
        box["checked"] = "checked"
    elif box.has_attr("checked"):
        del box["checked"]

def assert_checkbox(form, name, checked):
    box = form.find("input", {"name": f"data[{name}]"})
    assert box is not None, f"no checkbox for '{name}' in form"
    assert box.has_attr("checked") == checked, f"checkbox '{name}' checked={box.has_attr('checked')}, expected {checked}"

def test_calendar_component_checkboxes(browser: mechanicalsoup.StatefulBrowser, backend: Backend):
    backend.install(browser)
    create_test_user(browser)
    create_test_calendar(browser)

    # New calendars enable only events; the events checkbox can turn them off
    browser.select_form("form")
    form = browser.get_current_form().form
    assert_checkbox(form, "events", True)
    assert_checkbox(form, "todos", False)
    assert_checkbox(form, "notes", False)

    browser.select_form("form")
    form = browser.get_current_form().form
    set_checkbox(form, "events", False)
    set_checkbox(form, "todos", True)
    browser.submit_selected()

    # The edit form is shown again after saving, reflecting the stored state
    browser.select_form("form")
    form = browser.get_current_form().form
    assert_checkbox(form, "events", False)
    assert_checkbox(form, "todos", True)
    assert_checkbox(form, "notes", False)

    # Reopening the form keeps the state, so the values were persisted
    navigate_to_user_calendars(browser)
    find_and_follow_row_link(browser, "test calendar", "edit")
    browser.select_form("form")
    form = browser.get_current_form().form
    assert_checkbox(form, "events", False)
    assert_checkbox(form, "todos", True)
    assert_checkbox(form, "notes", False)

    # Enabling events again adds them back on top of the enabled todos
    form = browser.get_current_form().form
    set_checkbox(form, "events", True)
    browser.submit_selected()

    browser.select_form("form")
    form = browser.get_current_form().form
    assert_checkbox(form, "events", True)
    assert_checkbox(form, "todos", True)
    assert_checkbox(form, "notes", False)
