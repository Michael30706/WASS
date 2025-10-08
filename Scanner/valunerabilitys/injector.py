import Scanner.crawler.selenium_crawler
import Scanner.util as util
from bs4 import BeautifulSoup
from selenium.webdriver.common.by import By  # Import By
import requests
from selenium.common.exceptions import InvalidElementStateException, NoSuchElementException, TimeoutException
import time
from selenium.common.exceptions import NoAlertPresentException
from selenium.webdriver.common.alert import Alert
from selenium.common.exceptions import WebDriverException
from selenium.common.exceptions import StaleElementReferenceException
from Scanner.Exceptions import *
import threading
from datetime import datetime
import json

FINISHED_TICKING = -1
REPORT_NAME = "Report-" + datetime.now().strftime("%Y-%m-%d_%H-%M") + ".json"


class Injector:
    def __init__(self, site_map, injections, crawler):
        self.site_map = site_map
        self.injections = injections
        self.driver = Scanner.crawler.selenium_crawler.set_up_webdriver()
        self.driver.get(site_map[0])
        cookies = crawler.driver.get_cookies()
        print(cookies)
        for cookie in cookies:
            self.driver.add_cookie(cookie)
        self.crawler = crawler
        self.drivers = []
        for _ in range(3):
            driver = Scanner.crawler.selenium_crawler.set_up_webdriver()
            driver.get(site_map[0])
            for cookie in cookies:
                driver.add_cookie(cookie)
            self.drivers.append(driver)

        self.urls = []
        self.lock = threading.Lock()
        self.map_sections = []
        prev_index = 0
        print(len(site_map))
        for i in range(1, len(self.drivers) + 1):
            end_index = (i * len(site_map) // len(self.drivers))
            sub_list = self.site_map[prev_index:end_index:]
            prev_index = end_index
            self.map_sections.append(sub_list)

    def check_and_handle_alert(self, driver):
        """
        Method Handles alerts
        :param driver:
        :return:
        :return: True if any alert was found, False otherwise
        """
        count = 0
        try:
            alert = Alert(driver)
            while alert:
                print(f"Alert detected with text: {alert.text}")
                alert.dismiss()  # or alert.accept()
                count += 1
                alert = Alert(driver)
            return True
        except NoAlertPresentException:
            print("No alert present.")
            return count > 0

    def inject(self, url, buttons=None, text_boxes=None, driver=Scanner.crawler.selenium_crawler.set_up_webdriver(),
               injection=''):
        """
        Method injects the payload into the webpage by putting the payload in all text boxes for each button and pressing them (if text_boxes or buttons is None).
        Yet, if buttons and text boxes are given the method will put the payload in all text boxes given for each given button and will press it.
        :param injection:
        :param driver:
        :param url: the url of the web page
        :param buttons: selenium button objects
        :param text_boxes: selenium text box objects
        :return: None
        """
        index = 0
        try:
            if buttons is None or text_boxes is None:
                driver.get(url)
                driver.execute_script(
                    "window.alert = function() {}; window.confirm = function() {}; window.prompt = function() {};")
                # util.get_page_with_js(driver)
                buttons = driver.find_elements(By.TAG_NAME, 'button') + driver.find_elements(By.XPATH,
                                                                                             "//input[@type='submit']")

                text_boxes = driver.find_elements(By.XPATH,
                                                  "//input[@type='text'] | //input[@type='email'] | //input[@type='password'] | //textarea | //input[@type='submit']")

            # self.check_and_handle_alert(driver)

            driver.execute_script(
                "window.alert = function() {}; window.confirm = function() {}; window.prompt = function() {};")
            self.check_and_handle_alert(driver)

            for text_box in text_boxes:
                script = """
                arguments[0].removeAttribute('maxlength');
                """

                driver.execute_script(script, text_box)
            print(text_boxes)
            for button in buttons:
                for j, text_box in enumerate(text_boxes):
                    try:
                        text_box.clear()
                        if text_box.get_attribute('type') is not None and text_box.get_attribute('type') == 'email':
                            text_box.send_keys('sus@gmail.com')
                        elif text_box.get_attribute('pattern') is not None and 'http' in text_box.get_attribute(
                                'pattern'):
                            text_box.send_keys('https://example.com/')
                        else:
                            text_box.send_keys(injection)
                    except StaleElementReferenceException:
                        print('', end="")
                    except InvalidElementStateException:
                        print(
                            f"{text_box.accessible_name if text_box.accessible_name else text_box.tag_name} textbox is not in a valid state for interaction.")
                    except NoSuchElementException:
                        print("The text box was not found on the page.")
                    except TimeoutException:
                        print("Timed out waiting for the element to become interactable.")
                    except Exception as e:
                        print(f"An unexpected error occurred: {str(e)}")
                        print(text_box)
                try:
                    time.sleep(0.1)
                    if button.text is not None and "Clear" not in button.text or button.text is None:
                        button.click()
                    time.sleep(0.1)
                    self.check_and_handle_alert(driver)
                except StaleElementReferenceException:
                    button.click()
                    print('', end="")
                except InvalidElementStateException:
                    print(
                        f"{button.accessible_name if button.accessible_name else button.tag_name} Button is not in a valid state for interaction.")
                except NoSuchElementException:
                    print("The button was not found on the page.")
                except TimeoutException:
                    print("Timed out waiting for the element to become interactable.")
                except WebDriverException as e:
                    print(f"WebDriver setup error:{e}")
                except Exception as e:
                    print(f"An unexpected error occurred: {str(e)}")
                index += 1
        except StaleElementReferenceException:
            print('Stale element exception... trying to inject again..')
            driver.refresh()
            # self.inject(url, driver=driver, injection=injection)

    def inject_forms(self, url, driver, injection):
        """
        Method injects the payload in all forms in the url web page
        :param injection:
        :param driver:
        :param url: the url given
        :return: None
        """
        driver.get(url)
        util.get_page_with_js(driver)

        # Locate all forms on the page
        self.check_and_handle_alert(driver)
        forms = driver.find_elements(By.TAG_NAME, 'form')
        for form in forms:
            try:

                buttons = form.find_elements(By.TAG_NAME, 'button') + form.find_elements(By.XPATH,
                                                                                         "//input[@type='submit']")

                text_boxes = form.find_elements(By.XPATH,
                                                "//input[@type='text'] | //input[@type='email'] | //input[@type='password'] | //textarea | //input[@type='submit']")
            except StaleElementReferenceException:
                print('stale element not found...')
                continue
            self.inject(url, buttons, text_boxes, driver, injection)

    def attack(self, driver_index):
        try:
            driver = self.drivers[driver_index]
            url_section = self.map_sections[driver_index]
            for url in url_section:
                for injection in self.injections:
                    self.inject_forms(url, driver, injection)
                    time.sleep(0.1)
                    if self.check_result(driver):
                        with self.lock:
                            self.urls.append(url)
                    if url not in self.urls:
                        self.inject(url, driver, injection=injection)
                        time.sleep(0.1)
                        if self.check_result(driver):
                            with self.lock:
                                self.urls.append(url)
        except Exception as e:
            print(e)

    def scan(self):
        """
        Method injects the given payload in the constructor and checks the results
        :return: a list of urls/objects of vulnerabilities in which the injection worked
        """
        threads = []

        for i in range(len(self.drivers)):
            t = threading.Thread(target=self.attack, args=(i,))
            t.start()
            threads.append(t)

        for thread in threads:
            thread.join()

        return self.urls

    def check_result(self, driver):
        return False


class Timer:
    def __init__(self, time):
        self.time = time
        self.t = threading.Thread(target=lambda: self.timer_thread())
        self.t.daemon = True  # make him background, detach him
        if time <= 0:
            raise InvalidTime(self)

    def start(self):
        """
        Method starts the ticking thread
        :return: None
        """
        self.t.start()

    def finished(self):
        """
        Method checks if the timer finished ticking
        :return: True if timer finished, False otherwise
        """
        return self.time == FINISHED_TICKING

    def timer_thread(self):
        """
        Method used as a thread to make the timer function (tick). After the timer finished waiting the time given,
        it sets the time member to FINISHED_TICKING const code
        :return: None
        """
        time.sleep(self.time)
        self.time = FINISHED_TICKING


class BlindSqli(Injector):
    def __init__(self, site_map, injection, crawler, wait_time):
        super().__init__(site_map, injection, crawler)
        self.wait_time = wait_time
        self.timer = Timer(wait_time)

    def inject(self, url, buttons=None, text_boxes=None, driver=Scanner.crawler.selenium_crawler.set_up_webdriver(),
               injection=''):
        """
        Method inject as in the father class but starts a timer before executing the usual script
        :param injection:
        :param driver:
        :param url: the url of the web page
        :param buttons: selenium button objects
        :param text_boxes: selenium text box objects
        :return: None
        """
        self.timer = Timer(self.wait_time)
        self.timer.start()
        super().inject(url, buttons, text_boxes, driver, injection)

    def scan(self):
        """
        Method scans for Osi and logs data about the injections found in JSON format.
        """
        for i in range(len(self.drivers)):
            self.attack(i)

        urls = self.urls
        findings = []
        for url in urls:
            finding = {
                "url": url,
                "injection_type": "Blind sqli",  # You can customize this further
                "injection": self.injections,
                "timestamp": datetime.utcnow().isoformat()
            }
            findings.append(finding)
            print(f'blind sqli  Found in {url}')

        mutex = threading.Lock()
        with mutex:
            util.write_to_json(REPORT_NAME, findings)

    def check_result(self, driver):
        """
        Method checks for Blind sql injection in the html code of the web page
        :return: True if found Blind sql injection, False otherwise
        """
        return self.timer.finished()


class Xss(Injector):
    def __init__(self, site_map, injection, crawler, section='script',
                 success_string='alert(1)'):  # use maybe another server to send the injection to
        super().__init__(site_map, injection, crawler)
        self.section = section
        self.success_string = success_string

    def scan(self):
        """
        Method scans for Osi and logs data about the injections found in JSON format.
        """
        urls = super().scan()
        findings = []

        for url in urls:
            finding = {
                "url": url,
                "injection_type": "Xss",  # You can customize this further
                "injection": self.injections,
                "timestamp": datetime.utcnow().isoformat()
            }
            findings.append(finding)
            print(f'Xss Found in {url}')

        mutex = threading.Lock()
        with mutex:
            util.write_to_json(REPORT_NAME, findings)

    def check_result(self, driver):
        """
        Method checks for XSS in the html code of the web page
        :return: True if found XSS, False otherwise
        """
        self.check_and_handle_alert(driver)
        if not driver.page_source:
            return False
        soup = BeautifulSoup(driver.page_source, 'html.parser')
        scripts = soup.find_all(self.section)
        for s in scripts:
            if self.success_string in s.get_text():
                return True
        return False


class XssAlertBased(Xss):
    def check_result(self, driver):
        """
        Method checks for an alert based XSS
        :return: True if found XSS, False otherwise
        """
        return self.check_and_handle_alert(driver) or super().check_result(driver)


class XssGetRequestBased(Xss):

    def __init__(self, site_map, injection, crawler, section='script',
                 success_string='alert(1)'):  # use maybe another server to send the injection to
        super().__init__(site_map, injection, crawler, section, success_string)
        self.section = section
        self.success_string = success_string

    def inject(self, url, buttons=None, text_boxes=None, driver=Scanner.crawler.selenium_crawler.set_up_webdriver(),
               injection=''):
        """
        Method inject as in the father class but retrieves the count of GET requests before executing the usual script
        :param injection:
        :param driver:
        :param url: the url of the web page
        :param buttons: selenium button objects
        :param text_boxes: selenium text box objects
        :return: None
        """
        # self.curr_count = self.get_count(url)
        super().inject(url, buttons, text_boxes, driver, injection)
        # time.sleep(0.2)
        # if buttons is None or text_boxes is None:
        #    self.curr_count = self.get_count(url)

    def check_result(self, driver):
        """
        Method checks for a server based XSS
        :return: True if found XSS, False otherwise
        """
        res = requests.get('http://localhost/server/counter.php')
        soup = BeautifulSoup(res.text, "html.parser")
        tags = soup.find('h1')

        if tags is None:
            return False

        for tag in tags:
            vulnerability_and_url = tag.text.strip().split(' ---> ')
            vul = vulnerability_and_url[0]
            url = vulnerability_and_url[-1]
            if vul == 'XssRequestBased' and util.remove_all_params(driver.current_url) == util.remove_all_params(
                    url):
                return True
        return False


class Osi(Injector):
    def __init__(self, site_map, injection, crawler, success_string):
        super().__init__(site_map, injection, crawler)
        self.success_string = success_string

    def scan(self):
        """
        Method scans for Osi and logs data about the injections found in JSON format.
        """
        urls = super().scan()
        findings = []

        for url in urls:
            finding = {
                "url": url,
                "injection_type": "Osi",  # You can customize this further
                "injection": self.injections,
                "timestamp": datetime.utcnow().isoformat()
            }
            findings.append(finding)
            print(f'Osi Found in {url}')

        mutex = threading.Lock()
        with mutex:
            util.write_to_json(REPORT_NAME, findings)

    def check_result(self, driver):
        """
        Method checks for Osi in the HTML code of the web page.
        """
        if not driver.page_source:
            return False
        return self.success_string in driver.page_source
