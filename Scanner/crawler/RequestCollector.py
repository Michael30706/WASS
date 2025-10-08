
import json
from urllib.parse import urlparse
import time
from selenium.common.exceptions import WebDriverException, InvalidElementStateException
from selenium.common.exceptions import StaleElementReferenceException
from selenium.webdriver.common.by import By
from Scanner.crawler.selenium_crawler import get_driver_with_cdp


class RequestCollector:
    def __init__(self, site_map, cookies=[], driver=get_driver_with_cdp()):
        self.site_map = site_map
        self.cookies = cookies
        self.driver = driver

    def get_raw_http_requests(self):
        logs = self.driver.get_log('performance')
        requests_list = []
        for entry in logs:
            log = json.loads(entry['message'])['message']
            if log['method'] == 'Network.requestWillBeSent':
                request_string = ''
                request = log['params']['request']
                method = request.get('method', 'POST')
                url = request.get('url', '')
                headers = request.get('headers', {})
                post_data = request.get('postData', None)  # Extract postData if available

                parsed_url = urlparse(url)
                path = parsed_url.path or '/'
                if parsed_url.query:
                    path += '?' + parsed_url.query

                request_line = f"{method} {path} HTTP/1.1\n"
                request_string += request_line

                for header, value in headers.items():
                    request_string += f"{header}: {value}\n"

                if post_data:
                    request_string += "\n" + post_data

                requests_list.append(request_string)

        return requests_list

    def collect_requests(self):
        requests_dict = {}
        for url in self.site_map:
            self.driver.get(url)
            # driver.delete_all_cookies()
            for cookie in self.cookies:
                self.driver.add_cookie(cookie)
            self.driver.get(url)
            self.driver.refresh()
            text_boxes = self.driver.find_elements(By.XPATH,
                                                   "//input[@type='text'] | //input[@type='email'] | //input[@type='password'] | //textarea")
            buttons = self.driver.find_elements(By.TAG_NAME, 'button')
            inputs = self.driver.find_elements(By.XPATH, "//input[@type='button' or @type='submit']")

            # Combine both lists into a single list of clickable elements
            clickable_elements = buttons + inputs
            # WebDriverWait(driver, 10).until(EC.element_to_be_clickable((By.TAG_NAME, 'button')))
            for button in clickable_elements:
                for j, text_box in enumerate(text_boxes):
                    try:
                        text_box.clear()
                        text_box.send_keys(str(j) * 6)
                        time.sleep(0.1)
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
                try:
                    time.sleep(0.2)
                    button.click()
                except StaleElementReferenceException:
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
            requests_dict[url] = self.get_raw_http_requests()
        return requests_dict
