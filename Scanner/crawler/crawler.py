import requests
from bs4 import BeautifulSoup
from urllib.parse import urljoin
from selenium.webdriver.chrome.options import Options
from scapy.all import *
from threading import Thread, Event
from time import sleep
from scapy.layers.inet import IP, TCP
from scapy.layers.http import HTTPRequest
import socket
import psutil
import json
from urllib.parse import urlparse
from selenium import webdriver
from selenium.common.exceptions import WebDriverException
from selenium.common.exceptions import StaleElementReferenceException
from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC



packet_list = []
requests_dict = {}
curr_addr = ''
PUBLIC_IP = "8.8.8.8"
PUBLIC_IP_PORT = 80
HTTP_RESPONSE = 200
LOOP_BACK_IP = "127.0.0.1"
SNIFFER_SLEEP_TIME = 2.0
HTML_HREF_TAG = 'href'


def set_up_webdriver():
    # Set up Chrome options
    chrome_options = Options()
    # chrome_options.add_argument("--headless")  # Run in headless mode
    # chrome_options.add_argument("--disable-gpu")  # Disable GPU acceleration
    # chrome_options.add_argument("--no-sandbox")  # Bypass OS security model
    # chrome_options.add_argument("--disable-dev-shm-usage")  # Overcome limited resource problems
    driver = webdriver.Chrome(options=chrome_options)
    return driver


def get_local_ip():
    """
    Method gets the local ip
    :return: The local ip
    """
    # Create a socket and connect to a public address to get the local IP
    s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    try:
        # Connect to a public IP and port (doesn't actually send data)
        s.connect((PUBLIC_IP, PUBLIC_IP_PORT))
        local_ip = s.getsockname()[0]
    except Exception:
        local_ip = LOOP_BACK_IP  # Fallback to loopback
    finally:
        s.close()
    return local_ip


class Sniffer(Thread):
    def __init__(self, interface="Ethernet"):
        super().__init__()
        self.daemon = True
        self.socket = None
        # Get all network interfaces and their details
        interfaces = psutil.net_if_addrs()

        # Make sure the name doesn't miss special chars
        for interface_name, addresses in interfaces.items():
            if interface in interface_name:
                interface = interface_name
        self.interface = interface
        self.stop_sniffer = Event()

    def run(self):
        """
        Method is called after the function start is called, the current override version
        of the function sniffs the HTTP packets
        :return: None
        """
        self.socket = conf.L2socket(iface=self.interface)

        sniff(
            opened_socket=self.socket,
            prn=self.print_packet,
            stop_filter=self.should_stop_sniffer
        )

    def join(self, timeout=None):
        """
        A modified version of join to change the stop_sniffer flag
        :param timeout: how much time to delay
        :return: None
        """
        self.stop_sniffer.set()
        super().join(timeout)

    def should_stop_sniffer(self, packet):
        """
        :param packet: the current packet
        :return: the current stop_sniffer flag state
        """
        return self.stop_sniffer.is_set()

    def print_packet(self, packet):
        """
        Method prints an alert that an HTTP packet was captured and appends it to the current packet_list
        :param packet: the packet caught
        :return: None
        """
        global packet_list
        local_ip = get_local_ip()
        ip_layer = packet.getlayer(IP)
        tcp_layer = packet.getlayer(TCP)
        http_layer = packet.getlayer(HTTPRequest)

        if tcp_layer is not None and http_layer is not None and '200 ok' not in http_layer:
            if ip_layer is None or ip_layer.src == local_ip:
                already_sniffed = False
                for i in range(len(packet_list)):
                    if bytes(http_layer).decode('utf-8', errors='ignore') == bytes(packet_list[i]).decode('utf-8',
                                                                                                          errors='ignore'):
                        already_sniffed = True

                if not already_sniffed:
                    packet_list.append(http_layer)

                if ip_layer is not None:
                    print(f"[!] New HTTP Data: {ip_layer.src} -> {ip_layer.dst}")
                else:
                    print(f"[!] New HTTP Data")
                print(http_layer)


def get_driver_with_cdp():
    chrome_options = Options()
    # chrome_options.add_argument("--headless")  # Optional: run in headless mode
    chrome_options.set_capability("goog:loggingPrefs", {"performance": "ALL"})

    # Initialize the Chrome driver
    driver = webdriver.Chrome(options=chrome_options)
    return driver


def get_raw_http_requests(driver):
    logs = driver.get_log('performance')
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


# Function to fetch and parse a web page
def fetch_page(session, url):
    """
    Function gets the html content of the page using a GET request
    :param session:
    :param url: the page url
    :return: page's content
    """
    try:
        response = session.get(url)
        if response.status_code == HTTP_RESPONSE:
            return response.content
        else:
            print(f"Failed to fetch {url}. Status code: {response.status_code}")
            return None
    except requests.exceptions.RequestException as e:
        print(f"Error fetching {url}: {str(e)}")
        return None


def extract_links(html_content, base_url):
    """
    Function to extract all of the links of an html page through the hrefs
    :param html_content: all of the html of an address
    :param base_url: the address of the html content
    :return: a list of links on the html page
    """

    links = []
    soup = BeautifulSoup(html_content, 'html.parser')
    for link in soup.find_all('a', href=True):
        href = link.get(HTML_HREF_TAG)
        full_url = urljoin(base_url, href)
        links.append(full_url)
    return links


def login(address, username, password):
    credentials = [username, password]
    driver = set_up_webdriver()
    driver.get(address)
    buttons = driver.find_elements(By.TAG_NAME, 'button') + driver.find_elements(By.XPATH, "//input[@type='submit']")

    text_boxes = driver.find_elements(By.XPATH,
                                      "//input[@type='text'] | //input[@type='email'] | //input[@type='password'] | //textarea | //input[@type='submit']")
    for button in buttons:
        for j, text_box in enumerate(text_boxes):
            try:
                text_box.clear()
                text_box.send_keys(credentials[min(j, 1)])
            except:
                print('error')
        try:
            sleep(0.1)
            button.click()
        except:
            print('no button found')
    cookies = driver.get_cookies()
    new_url = driver.current_url
    # driver.quit()
    return cookies, new_url


def extract_requests(loging_addr, visited_urls, username, password, cookies=[]):
    """
    Method presses all possible buttons in a webpage and by it extracts all the requests relevant
    into the global dictionary requests_dict
    :param cookies: another session's cookie in order to skip the login
    :param loging_addr: the address of the login page
    :return: None
    """
    global requests_dict, curr_addr, packet_list
    # start the sniffer
    # sniffer = Sniffer("\\Device\\NPF_Loopback")
    print("[*] Start sniffing...")
    # sniffer.start()

    # set login here

    credentials = [username, password]
    driver = get_driver_with_cdp()
    driver.get(loging_addr)
    buttons = driver.find_elements(By.TAG_NAME, 'button') + driver.find_elements(By.XPATH, "//input[@type='submit']")

    text_boxes = driver.find_elements(By.XPATH,
                                      "//input[@type='text'] | //input[@type='email'] | //input[@type='password'] | //textarea | //input[@type='submit']")

    for button in buttons:
        #v print(button.text)
        for j, text_box in enumerate(text_boxes):
            try:
                text_box.clear()
                text_box.send_keys(credentials[min(j, 1)])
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
            sleep(0.1)
            print('eeeee')
            button.click()
            print('yeet')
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
    requests_dict[loging_addr] = get_raw_http_requests(driver)
    cookies = driver.get_cookies()

    # login func end

    for url in visited_urls:
        print(url)
        driver.get(url)
        # driver.delete_all_cookies()
        for cookie in cookies:
            driver.add_cookie(cookie)
        driver.get(url)
        driver.refresh()
        text_boxes = driver.find_elements(By.XPATH,
                                          "//input[@type='text'] | //input[@type='email'] | //input[@type='password'] | //textarea")
        buttons = driver.find_elements(By.TAG_NAME, 'button')
        inputs = driver.find_elements(By.XPATH, "//input[@type='button' or @type='submit']")

        # Combine both lists into a single list of clickable elements
        clickable_elements = buttons + inputs
        WebDriverWait(driver, 10).until(EC.element_to_be_clickable((By.TAG_NAME, 'button')))
        for button in clickable_elements:
            for j, text_box in enumerate(text_boxes):
                try:
                    text_box.clear()
                    text_box.send_keys(str(j) * 6)
                    # sleep(4)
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
                sleep(0.2)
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
        requests_dict[url] = get_raw_http_requests(driver)

    # sniffer.join(SNIFFER_SLEEP_TIME)
    # if sniffer.is_alive():
    #    sniffer.socket.close()

    driver.quit()


def web_crawler(seed_url, username, password, session=requests.session(), cookies=[], max_depth=3):
    """
    Function to crawl a website starting from a seed URL
    :param cookies:
    :param session:
    :param seed_url: the url to create a sitemap from
    :param max_depth:  how deep to crawl
    :return: None
    """
    visited_urls = []
    queue = [(seed_url, 1)]  # (url, depth)
    index = 0
    while queue and index < 20:  # Number of links in sitemap
        url, depth = queue.pop(0)

        if depth > max_depth:
            continue
        if url in visited_urls:
            continue

        print(f"Crawling {url} at depth {depth}")
        html_content = fetch_page(session, url)
        if html_content:
            visited_urls.append(url)
            links = extract_links(html_content, url)

            for link in links:
                parsed_url = urlparse(link)
                if parsed_url.scheme in ['http', 'https'] and parsed_url.netloc == urlparse(seed_url).netloc:
                    queue.append((link, depth + 1))
        index += 1
    print(visited_urls)

    extract_requests(seed_url, visited_urls, username, password, cookies)
    print("extraction done!")
    return requests_dict
