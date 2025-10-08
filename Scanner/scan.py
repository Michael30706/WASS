from selenium.common.exceptions import InvalidArgumentException, SessionNotCreatedException
import crawler.selenium_crawler as selenium_crawler
from Scanner.valunerabilitys.injector import *
from Scanner.valunerabilitys.RequestScanner import *
from Scanner.crawler.RequestCollector import *
from threading import Thread
import requests
import time
from payloads import *

MAX_PAYLOADS = 10


def scan_injectors(injectors):
    threads = []
    for injector in injectors:
        t = Thread(target=injector.scan)
        t.start()
        threads.append(t)
        time.sleep(2)

    for thread in threads:
        thread.join()


def run_scan(address):
    try:
        max_links = 40
        max_depth = 6

        selenium_crawler_instance = selenium_crawler.Crawler(address, ['php'])
        site_map = selenium_crawler_instance.crawl()
        print(f"[+] Site Map: {site_map}")

        # Request collection phase
        collector = RequestCollector(site_map, driver=selenium_crawler_instance.driver)
        requests_dict = collector.collect_requests()

        results = {}

        # CSRF Scan
        session = requests.session()
        scanner = Csrf(requests_dict, session, None)
        csrf_attempts = scanner.check_vulnerability()
        results['csrf'] = csrf_attempts
        print("CSRF found ----> ", csrf_attempts)

        # SSRF Scan
        session = requests.session()
        scanner = Ssrf(requests_dict, session, None)
        ssrf_attempts = scanner.check_vulnerability()
        results['ssrf'] = ssrf_attempts
        print("SSRF found ----> ", ssrf_attempts)

        # SQLi Scan
        session = requests.session()
        scanner = Sqli(requests_dict, session, None, BLIND_SQLI_BASED_PAYLOADS, 3)
        sqli_attempts = scanner.check_vulnerability()
        results['sqli'] = sqli_attempts
        print("SQLi found ----> ", sqli_attempts)

        # Refresh driver for further scanning
        selenium_crawler_instance.driver.refresh()

        # OSI + XSS Request-based scan
        with open('osi-succes-string.txt', 'r') as file:
            content = file.read()

        scan_injectors([
            XssGetRequestBased(site_map, XSS_GET_REQUEST_BASED_PAYLOADS[:3], selenium_crawler_instance),
            Osi(site_map, OSI_PAYLOADS[:3], selenium_crawler_instance, content)
        ])

        # XSS Alert-based scan
        injector = XssAlertBased(site_map, XSS_PAYLOADS, selenium_crawler_instance, 'script', 'alert')
        injector.scan()

        # Blind SQLi Scan
        injector = BlindSqli(site_map, BLIND_SQLI_BASED_PAYLOADS[:3], selenium_crawler_instance, 5)
        injector.scan()

        selenium_crawler_instance.driver.quit()
        print('FINISHED SCANNING!')

        results['status'] = 'Scan completed'
        results['site_map'] = site_map
        return REPORT_NAME

    except SessionNotCreatedException as e:
        return {"error": f"WebDriver setup error: Session creation: {e}"}
    except InvalidArgumentException as e:
        return {"error": f"WebDriver setup error: Invalid argument: {e}"}
    except InvalidTime as e:
        return {"error": e.what()}
