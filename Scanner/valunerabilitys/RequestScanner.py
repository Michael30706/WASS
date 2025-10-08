import requests
import time
from Scanner.valunerabilitys.requests_tools import extract_http_request_details, get_path_parameters
from Scanner.crawler.selenium_crawler import Crawler
from Scanner.util import compare_pages
from bs4 import BeautifulSoup
import Scanner.util as util


class RequestScanner:
    def __init__(self, requests_dict, session=requests.session(), cookies=None):
        self.requests_dict = requests_dict
        self.session = session
        if cookies:
            requests_cookies = {cookie['name']: cookie['value'] for cookie in cookies}
            self.session.cookies.update(requests_cookies)

    def check_vulnerability(self):
        success_tuples = []
        for link, requests_item in self.requests_dict.items():
            if 'upload' in link or 'setup' in link or 'view_help.php' in link:  # TODO: Change it later
                continue
            print("checking: ", link)
            time.sleep(1)
            res = self.session.get(link)
            # print(f'Got to the link {link} with status code: {res.status_code}')
            for raw_request in list(requests_item):
                # method, path, headers, data = extract_http_request_details(raw_request)
                if self.check_request(link, raw_request):  # TODO: Add support to more content-types
                    success_tuples.append((link, raw_request))
        self.session.close()
        return success_tuples

    def check_request(self, link, raw_request):
        pass


class Ssrf(RequestScanner):
    def __init__(self, requests_dict, session=requests.session(), cookies=None, payload='http://localhost/'):
        super().__init__(requests_dict, session, cookies)
        self.payload = payload

    def check_request(self, link, raw_request):
        method, path, headers, data = extract_http_request_details(raw_request)
        if data:
            if method == 'POST':
                # print('Before changes:\n', raw_request, '\n\n')
                res = self.session.post(Crawler.get_main_domain(link) + path, data=data)
                prev_status = res.status_code
                prev_result = res.text
                values = get_path_parameters('?' + data, True)
                # print(values)
                for value in values:
                    # print(self.payload.replace('XXXXX', link))
                    new_data = data.replace(value, self.payload.replace('XXXXX', link))

                    headers['Content-Length'] = str(len(new_data))
                    raw_request = raw_request.replace(data, new_data)
                    # print(raw_request)
                    res = self.session.post(Crawler.get_main_domain(link) + path, data=new_data, headers=headers)

                    res_helper_server = requests.get('http://localhost/server/counter.php')
                    soup = BeautifulSoup(res_helper_server.text, "html.parser")
                    tags = soup.find('h1')
                    if tags is not None:
                        for tag in tags:
                            vulnerability_and_url = tag.text.strip().split(' ---> ')
                            vul = vulnerability_and_url[0]
                            url = vulnerability_and_url[-1]
                            if vul == 'SsrfRequestBased' and util.remove_all_params(
                                    link) == util.remove_all_params(url):
                                return True
                    if (res.status_code == prev_status and compare_pages(prev_result,
                                                                         res.text) > 20) or res.elapsed.total_seconds() > 5:
                        return True
                return False
        return False


class Csrf(RequestScanner):
    def __init__(self, requests_dict, session=requests.session(), cookies=None):
        super().__init__(requests_dict, session, cookies)

    def check_request(self, link, raw_request):
        """
        Determines if an HTTP request is potentially vulnerable to CSRF.

        A request is considered vulnerable if:
        1. It is a state-changing request (not GET).
        2. There is no CSRF token in headers or request body.
        3. No Authorization header is present.
        4. The Origin or Referer headers do not match the Host header.
        """

        # Extract request details
        method, path, headers, data = extract_http_request_details(raw_request)

        #  CSRF attacks don't apply to GET requests
        if method == 'GET':
            return False

        #  Extract important headers
        host = headers.get("Host", "").strip()
        origin = headers.get("Origin", "").strip()
        referer = headers.get("Referer", "").strip()

        #  Check for CSRF token in headers
        csrf_headers = ["Authorization", "csrf_token", "X-CSRF-Token", "X-XSRF-TOKEN"]
        csrf_token_found = False

        # Remove CSRF headers if present
        modified_headers = headers.copy()
        for token in csrf_headers:
            if token in modified_headers:
                del modified_headers[token]
                csrf_token_found = True
                break  # Stop checking if at least one token is found
        #  Send the modified request without CSRF headers
        try:
            response = requests.request(method, link, headers=modified_headers, data=data, allow_redirects=False)

            # If the request still succeeds (e.g., status code 200), it indicates a possible CSRF vulnerability
            if response.status_code == 200:
                return True  # Potential CSRF vulnerability detected
        except requests.RequestException:
            pass  # Ignore network errors and continue

        #  Infer the expected domain from the Host header
        expected_domain = f"https://{host}" if host else ""

        #  Check if Origin and Referer are from a different domain
        origin_is_untrusted = origin and not origin.startswith(expected_domain)
        referer_is_untrusted = referer and not referer.startswith(expected_domain)

        #  Determine if the request is vulnerable
        if not csrf_token_found and (origin_is_untrusted or referer_is_untrusted):
            return True  # Vulnerable to CSRF

        return False  # No immediate CSRF risk detected


class Sqli(RequestScanner):
    def __init__(self, requests_dict, session=requests.session(), cookies=None, payloads=None, time=1):
        super().__init__(requests_dict, session, cookies)
        self.time = time
        if payloads is None:
            payloads = []
        self.payloads = payloads

    def check_request(self, link, raw_request):
        """
        Determines if an HTTP request is potentially vulnerable to SQL Injection
        """

        method, path, headers, data = extract_http_request_details(raw_request)
        if data and method == 'POST':
            values = get_path_parameters('?' + data, True)
            for payload in self.payloads:
                new_data = data
                for value in values:
                    new_data = new_data.replace(value, payload)
                    res = self.session.post(Crawler.get_main_domain(link) + path, data=new_data)
                    if res.elapsed.total_seconds() > self.time:
                        return True
            return False
        elif method == "GET":
            if '?' not in path:
                return False
            values = get_path_parameters('?' + path.split('?')[-1], True)
            for payload in self.payloads:
                for value in values:
                    new_path = path.replace(value, payload)
                    res = self.session.get(Crawler.get_main_domain(link) + new_path)
                    if res.elapsed.total_seconds() > self.time:
                        return True
        else:
            return False
