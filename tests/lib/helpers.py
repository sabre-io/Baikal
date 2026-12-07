import mechanicalsoup
import os
import sys
from urllib.parse import urljoin

BASE_URL = os.environ.get("BAIKAL_BASE_URL", "http://localhost/html/")
ROOT_DIR = os.environ.get("BAIKAL_ROOT_DIR", ".")
ADMIN_PASSWORD = "secret123"

_CHECKED_ASSET_URLS = set()

def _with_asset_check(method):
    def wrapper(self, *args, **kwargs):
        result = method(self, *args, **kwargs)
        page = self.get_current_page()
        if page is not None:
            base = page.find("base", href=True)
            base_url = urljoin(self.get_url(), base["href"]) if base else self.get_url()
            tags = page.find_all("script", src=True) + page.find_all("link", rel=("stylesheet", "icon"), href=True)
            for src in {tag.get("src") or tag.get("href") for tag in tags}:
                full_url = urljoin(base_url, src)
                if full_url not in _CHECKED_ASSET_URLS:
                    resp = self.session.get(full_url)
                    assert resp.status_code == 200, f"Asset '{full_url}' returned {resp.status_code}"
                    _CHECKED_ASSET_URLS.add(full_url)
        return result
    return wrapper

mechanicalsoup.StatefulBrowser.open = _with_asset_check(mechanicalsoup.StatefulBrowser.open)
mechanicalsoup.StatefulBrowser.submit_selected = _with_asset_check(mechanicalsoup.StatefulBrowser.submit_selected)

def follow_link_containing(browser: mechanicalsoup.StatefulBrowser, text_substring: str):
    text_substring = text_substring.lower()
    page = browser.get_current_page()
    link = None
    for a in page.find_all("a"):
        text = " ".join(a.get_text().split()).lower()
        if text and text_substring in text:
            link = a
            break
    if link is None:
        raise RuntimeError(f"No link containing '{text_substring}' found on page")
    browser.follow_link(link)

def setup_admin_password(browser: mechanicalsoup.StatefulBrowser):
    browser.open(BASE_URL)
    page = browser.get_current_page()
    assert "baïkal initialization wizard" in page.text.lower()
    browser.select_form("form")
    browser["data[admin_passwordhash]"] = ADMIN_PASSWORD
    browser["data[admin_passwordhash_confirm]"] = ADMIN_PASSWORD
    browser.submit_selected()

def assert_installed(browser: mechanicalsoup.StatefulBrowser):
    # Confirmation page
    page = browser.get_current_page()
    assert "baïkal is now installed, and its database properly configured" in page.text.lower()

    # Landing page
    browser.open(BASE_URL)
    page = browser.get_current_page()
    assert "baïkal is running alright" in page.text.lower()
    follow_link_containing(browser, "login")

    # Login page
    browser.select_form("form")
    browser["login"] = "admin"
    browser["password"] = ADMIN_PASSWORD
    browser.submit_selected()

def assert_dashboard(browser: mechanicalsoup.StatefulBrowser):
    page = browser.get_current_page()
    assert "dashboard" in page.text.lower()
    assert "about this system" in page.text.lower()

def follow_meta_redirect(browser: mechanicalsoup.StatefulBrowser):
    page = browser.get_current_page()
    meta = page.find("meta", attrs={"http-equiv": lambda x: x and x.lower() == "refresh"})
    if meta:
        content = meta.get("content", "")
        if "url=" in content.lower():
            idx = content.lower().index("url=")
            url = content[idx + 4:].strip()
            url = urljoin(browser.get_url(), url)
            browser.open(url)

def find_and_follow_row_link(browser: mechanicalsoup.StatefulBrowser, row_text: str, link_text: str):
    page = browser.get_current_page()
    row_text_lower = row_text.lower()
    link_text_lower = link_text.lower()
    for tr in page.find_all("tr"):
        if row_text_lower in tr.get_text(strip=True).lower():
            for a in tr.find_all("a"):
                if a.get_text(strip=True) and link_text_lower in a.get_text(strip=True).lower():
                    browser.follow_link(a)
                    return
    raise RuntimeError(f"No row containing '{row_text}' with link '{link_text}' found on page")

def assert_upgrade(browser: mechanicalsoup.StatefulBrowser):
    browser.open(BASE_URL)
    page = browser.get_current_page()
    assert "baïkal upgrade wizard" in page.text.lower()
    browser.follow_link(text="Start upgrade")
    page = browser.get_current_page()
    assert "baïkal has been successfully upgraded" in page.text.lower()
    browser.follow_link(text="Access the Baïkal admin")
    assert_dashboard(browser)

def dav_request(method: str, path: str, username: str, password: str, body: str = ""):
    import requests
    from urllib.parse import quote
    return requests.request(
        method, urljoin(BASE_URL, "dav.php/" + quote(path)),
        auth=requests.auth.HTTPDigestAuth(username, password),
        headers={"Content-Type": "application/xml"}, data=body.encode("utf-8"))
