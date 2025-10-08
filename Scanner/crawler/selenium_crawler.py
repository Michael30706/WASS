import time
import Scanner.util as util
from bs4 import BeautifulSoup
from urllib.parse import urljoin, urlparse
from selenium import webdriver
from selenium.webdriver.common.by import By  # Import By
from selenium.webdriver.chrome.options import Options
import requests
from selenium.common.exceptions import InvalidElementStateException, NoSuchElementException, TimeoutException
from Scanner.Exceptions import *

HTML_HREF_TAG = 'href'
ROBOTS_ERROR = "<p>The requested URL was not found on this server.</p>"
SUBDOMAINS_CAPTCHA = 'This page appears when Google automatically detects requests coming from your computer network which appear to be in violation of the <a href="//www.google.com/policies/terms/">Terms of Service</a>'


def set_up_webdriver():
    # Set up Chrome options
    chrome_options = Options()
    chrome_options.add_argument("--enable-javascript")
    chrome_options.add_argument("--disable-notifications")
    chrome_options.add_argument("--headless")  # Run in headless mode
    chrome_options.add_argument("--disable-gpu")  # Disable GPU acceleration
    chrome_options.add_argument("--no-sandbox")  # Bypass OS security model
    chrome_options.add_argument("--disable-dev-shm-usage")  # Overcome limited resource problems

    driver = webdriver.Chrome(options=chrome_options)
    return driver


def get_driver_with_cdp():
    chrome_options = Options()
    chrome_options.add_argument("--headless")  # Optional: run in headless mode
    chrome_options.set_capability("goog:loggingPrefs", {"performance": "ALL"})

    # Initialize the Chrome driver
    driver = webdriver.Chrome(options=chrome_options)
    return driver


class Crawler:
    def __init__(self, url, files=None, include_subdomains=False):
        self.driver = get_driver_with_cdp()
        self.seed_url = url
        if files:
            self.exceptional_files = files
        else:
            self.exceptional_files = []
        self.include_subdomains = include_subdomains

    @staticmethod
    def extract_subdomains(domain, search_depth=1, sleep_time=1):
        """
        Method extracts subdomains from the domain
        :param domain: the domain
        :param search_depth: how many google pages of links to go through
        :param sleep_time: sleep time between each page
        :return: a list of subdomains for the given domain
        """
        links = []
        # Custom headers to mimic a browser request
        headers = {
            "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/91.0.4472.124 Safari/537.36",
        }
        for i in range(1, search_depth + 1):
            url = f'https://www.google.com/search?q=site:{domain}&start={i}'
            print(url)
            res = requests.get(url, headers=headers)  # TODO: change it to a session later
            print(res.text)
            if SUBDOMAINS_CAPTCHA in res.text:
                raise SuspectedBotActivity()
            soup = BeautifulSoup(res.text, 'html.parser')
            for span in soup.find_all('span', dir='ltr'):
                link = span.get_text()
                if util.is_valid_url(link) and link not in links:
                    links.append(link)
            time.sleep(sleep_time)
        return links

    @staticmethod
    def get_main_domain(url):
        """
        Method extracts the main domain
        :param url: the url
        :return: the main domain (the address without the path)
        """
        parsed_url = urlparse(url)
        return parsed_url.scheme + '://' + parsed_url.netloc

    def extract_robots_links(self, content):
        """
        Extract the links of the robots.txt file
        :param content: the content of the file
        :return: a list of all links in the robots.txt file
        """
        if ROBOTS_ERROR in content:
            return []
        links = []
        lines = content.split('\n')
        for line in lines:
            if line.startswith('Allow: ') or line.startswith('Disallow: '):
                path = line.split(' ')[-1]
                links.append(Crawler.get_main_domain(self.seed_url) + path)
        if len(links) != 0:
            links[-1] = links[-1].split('<')[0]  # Remove html

        return links

    def login(self, username, password):
        """
        Method logs into the login page and changes the seed url
        :param username: the username for the login form
        :param password: the password for the login form
        :return: None
        """
        self.driver.get(self.seed_url)
        credentials = [username, password]
        buttons = self.driver.find_elements(By.TAG_NAME, 'button') + self.driver.find_elements(By.XPATH,
                                                                                               "//input[@type='submit']")

        text_boxes = self.driver.find_elements(By.XPATH,
                                               "//input[@type='text'] | //input[@type='email'] | //input[@type='password'] | //textarea | //input[@type='submit']")
        for button in buttons:
            for j, text_box in enumerate(text_boxes):
                try:
                    text_box.clear()
                    text_box.send_keys(credentials[min(j, 1)])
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
                button.click()
            except InvalidElementStateException:
                print(
                    f"{button.accessible_name if button.accessible_name else button.tag_name} Button is not in a valid state for interaction.")
            except NoSuchElementException:
                print("The button was not found on the page.")
            except TimeoutException:
                print("Timed out waiting for the element to become interactable.")
            except Exception as e:
                print(f"An unexpected error occurred: {str(e)}")
        self.seed_url = self.driver.current_url
        print(self.seed_url)

    def crawl(self, max_links=40, max_depth=3):
        """
        Method maps the website
        :param max_links: maximum links to put in the map
        :param max_depth: number of links to crawl per every page
        :return: all links crawled
        """

        visited_urls = []
        self.driver.get(self.get_main_domain(self.seed_url) + '/robots.txt')
        robots_links = self.extract_robots_links(self.driver.page_source)
        self.driver.get(self.seed_url)
        queue = [(self.seed_url, 1)]  # (url, depth)
        if self.include_subdomains:
            try:
                sub_domains = self.extract_subdomains(self.get_main_domain(self.seed_url), 10)
                for sub_domain in sub_domains:
                    queue.append((sub_domain, 1))
                print(sub_domains)
            except WassException as e:
                print('Subdomain scan failed:', e.what())

        while queue and len(visited_urls) < max_links:  # Number of links in sitemap
            url, depth = queue.pop(0)

            if depth > max_depth:
                continue
            if url in visited_urls:
                continue

            # self.driver.get(url)
            html_content = util.get_page_with_js(self.driver)

            if html_content and (
                    not util.is_url_file(url) or urlparse(url).path.split('.')[
                -1] in self.exceptional_files) and 'logout' not in url.lower().replace('-', '').replace(' ', ''):
                print(f"Crawling {url} at depth {depth}")
                visited_urls.append(url)
                links = self.driver.find_elements(By.TAG_NAME, 'a')
                for link in links:
                    extracted_url = link.get_attribute('href')
                    parsed_url = urlparse(extracted_url)
                    if parsed_url.scheme in ['http', 'https'] and parsed_url.netloc == urlparse(self.seed_url).netloc:
                        queue.append((extracted_url, depth + 1))
        visited_urls += robots_links
        return visited_urls
