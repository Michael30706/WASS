import requests
from bs4 import BeautifulSoup
import time

sleep_error_time = 0.1


def extract_http_request_details(raw_request):
    """
    :param raw_request: The request caught in the sniffing
    :return: The critical sections of the request
    """
    lines = raw_request.splitlines()

    # Extract the request line
    request_line = lines[0]
    method, path, _ = request_line.split()

    # Extract headers
    headers = {}
    for line in lines[1:]:
        if line.strip() == '':
            break  # Stop at the first empty line
        key, value = line.split(': ', 1)  # Split header key and value
        headers[key] = value

    # Extract body if there's any (after headers)
    body = '\n'.join(lines[len(headers) + 2:])  # +2 for request line and empty line
    return [method, path, headers, body]


def inject_vulnerability(session, link, method, path, headers, data, injection, timeout, replace_value):
    """
    :param replace_value: a value to replace it with the injection
    :param session: The session of the requests
    :param timeout: timeout for the response
    :param link: The link to the page the program will inject
    :param method: The method type of the request to send
    :param path: The path of the request to send (mostly GET)
    :param headers: The headers of the request to send
    :param data: The data attached to the request, injection included
    :param injection: The vulnerability to inject
    :return: returns The response to the injected request
    """
    response = ''
    if method.upper() == 'GET':
        response = session.get(link.replace(path.split('?')[0], path).replace(replace_value, injection),
                               headers=headers, timeout=timeout)
    elif method.upper() == 'POST':
        response = session.post(link, headers=headers, data=str(data).replace(replace_value, injection),
                                timeout=timeout)
    elif method.upper() == 'PUT':
        response = session.put(link, headers=headers, data=data, timeout=timeout)
    elif method.upper() == 'DELETE':
        response = session.delete(link, headers=headers, timeout=timeout)
    else:
        raise ValueError(f"Unsupported HTTP method: {method}")
    return response


def check_injection_status(response, section, success_string):
    """
    :param response: The response to analyze
    :param section: The section of the html code to check
    :param success_string: The indicator for a successful injection
    :return: True if the injection was successful and False otherwise
    """
    soup = BeautifulSoup(response, 'html.parser')
    scripts = soup.find_all(section)
    success = False
    for s in scripts:
        if success_string in s.get_text():
            success = True
    return success


def get_path_parameters(path, values=False):
    if '?' not in path:
        return []
    path = path[path.find('?') + 1::]
    params = path.split('&')
    keywords = []
    index = 0
    if values:
        index = -1
    for p in params:
        keywords.append(p.split('=')[index])
    return keywords


def test_request(session, link, method, path, headers, data, injection_text, timeout, replace_value, section_to_check,
                 success_indicator):
    try:
        response = inject_vulnerability(session, link, method, path, headers, data, injection_text, timeout,
                                        replace_value)
    except requests.exceptions.ReadTimeout:
        time.sleep(sleep_error_time)
        return [injection_text, link]
    success = False

    if section_to_check and success_indicator:
        success = check_injection_status(response.text, section_to_check, success_indicator)
    elif success_indicator:
        success = success_indicator in response.text

    if success:
        return [injection_text, link]
    return ["False", "False"]


def check_vulnerability(requests_dict, session, injection_text, section_to_check='', success_indicator='', timeout=20,
                        cookies=None):
    """
    Method checks if the vulnerability works in all the links of the website
    :param session:
    :param cookies: The cookies for the session (a logged-in session)
    :param timeout: an indication to know when delaying a response through a vulnerability worked
    :param requests_dict: The dictionary with the links as the keys and all the requests as items
    :param injection_text: The vulnerability to check
    :param section_to_check: The section to check in the html code response
    :param success_indicator: The text to look for to check if the injection worked
    :return: None
    """

    if cookies:
        requests_cookies = {cookie['name']: cookie['value'] for cookie in cookies}
        session.cookies.update(requests_cookies)
    results_list = []
    for link, requests_item in requests_dict.items():
        if 'upload' in link or 'setup' in link or 'view_help.php' in link:
            continue
        print("checking: ", link)
        time.sleep(1)
        session.get(link, timeout=timeout)
        for raw_request in list(requests_item):
            method, path, headers, data = extract_http_request_details(raw_request)

            keywords = get_path_parameters(path, True)
            # print(raw_request)
            for i in range(2):
                replace_value = str(i) * 6
                results_list.append(
                    test_request(session, link, method, path, headers, data, injection_text, timeout, replace_value,
                                 section_to_check, success_indicator))

            for keyword in keywords:
                results_list.append(
                    test_request(session, link, method, path, headers, data, injection_text, timeout, keyword,
                                 section_to_check, success_indicator))
    session.close()
    return results_list



