import mechanicalsoup
import requests
import socket
import threading
import time
from urllib.parse import urljoin
from lib.backends import Backend
from lib.helpers import (
    BASE_URL,
    follow_link_containing,
)


class MockIMAPServer(threading.Thread):
    def __init__(self, expected_user: str, expected_pass: str, port: int = 0):
        super().__init__()
        self.expected_user = expected_user
        self.expected_pass = expected_pass
        self._stop_event = threading.Event()
        self.server_socket = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        self.server_socket.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
        self.server_socket.bind(("127.0.0.1", port))
        self.port = self.server_socket.getsockname()[1]
        self.server_socket.listen(5)
        self.daemon = True

    def stop(self):
        self._stop_event.set()
        try:
            self.server_socket.close()
        except OSError:
            pass

    def run(self):
        while not self._stop_event.is_set():
            try:
                client, _addr = self.server_socket.accept()
            except OSError:
                break
            try:
                client.sendall(b"* OK IMAP4rev1 Service Ready\r\n")
                buffer = ""
                while not self._stop_event.is_set():
                    data = client.recv(1024)
                    if not data:
                        break
                    buffer += data.decode("utf-8", errors="replace")
                    while "\n" in buffer:
                        line, buffer = buffer.split("\n", 1)
                        line = line.strip("\r").strip()
                        if not line:
                            continue
                        parts = line.split(" ")
                        tag = parts[0].encode("utf-8")
                        cmd = parts[1].upper() if len(parts) > 1 else ""
                        if cmd == "CAPABILITY":
                            client.sendall(b"* CAPABILITY IMAP4rev1\r\n")
                            client.sendall(tag + b" OK CAPABILITY completed\r\n")
                        elif cmd == "LOGIN":
                            login_parts = line.split(" ", 3)
                            # IMAP LOGIN format: TAG LOGIN username password
                            if (
                                len(login_parts) >= 4
                                and login_parts[2].strip('"') == self.expected_user
                                and login_parts[3].strip('"') == self.expected_pass
                            ):
                                client.sendall(tag + b" OK LOGIN completed\r\n")
                            else:
                                client.sendall(tag + b" NO LOGIN failed\r\n")
                        elif cmd == "LOGOUT":
                            client.sendall(b"* BYE IMAP4rev1 Server logging out\r\n")
                            client.sendall(tag + b" OK LOGOUT completed\r\n")
                            break
                        else:
                            client.sendall(tag + b" OK command ignored\r\n")
            except OSError:
                pass
            finally:
                try:
                    client.close()
                except OSError:
                    pass


def test_imap_authentication(browser: mechanicalsoup.StatefulBrowser, backend: Backend):
    backend.install(browser)

    imap_user = "admin"
    imap_pass = "imap_secret_123"
    mock_imap = MockIMAPServer(imap_user, imap_pass)
    mock_imap.start()

    try:
        # Configure Baikal to use IMAP
        follow_link_containing(browser, "system settings")
        browser.select_form("form")
        browser["data[dav_auth_type]"] = "IMAP"
        browser.submit_selected()

        browser.select_form("form")
        browser["data[imap_connection]"] = f"127.0.0.1:{mock_imap.port}/imap/novalidate-cert"
        browser.submit_selected()

        page = browser.get_current_page()
        assert "error" not in page.text.lower()

        # Test WebDAV authentication against Baikal
        dav_url = urljoin(BASE_URL, "cal.php/principals/")

        time.sleep(0.2)

        # 1. Incorrect password
        response = requests.request("PROPFIND", dav_url, auth=(imap_user, "wrong_pass"))
        assert response.status_code == 401, f"Expected 401, got {response.status_code}"

        # 2. Correct password
        response = requests.request("PROPFIND", dav_url, auth=(imap_user, imap_pass))
        assert response.status_code in (200, 207), f"Expected 207 Multi-Status, got {response.status_code}"
    finally:
        mock_imap.stop()
