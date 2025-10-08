from cdifflib import CSequenceMatcher
import luhn
from time import sleep, time
import re
import os
from urllib.parse import urlparse, urlunparse
import json
# Constants
INITIAL_SLEEP_TIMER = 1.5  # Initial sleep time in seconds
THRESHOLD_DIFFERENCE = 5  # Threshold for percentage difference
SLEEP_INCREMENT = 0.5  # Increment for sleep time when JS is still loading
MAX_WAIT_TIME = 5  # Maximum total time to wait for page stabilization (in seconds)


def compare_pages(original, new):
    """
    Returns the percentage of difference between two HTML pages (given as strings).
    Example: ('abcd', 'abde') will return 25%.

    :param original: str -> the original HTML page
    :param new: str -> the new HTML page
    :return: float -> the percentage of difference
    """
    return 100 - (CSequenceMatcher(None, original, new).ratio() * 100)


def get_page_with_js(driver):
    """
    Waits for a page to stabilize by comparing the current page source
    with the new page source until the difference is less than the threshold.

    :param driver: webdriver -> The Selenium WebDriver instance
    :return: str -> The stabilized page source
    """
    sleep_timer = INITIAL_SLEEP_TIMER
    start_time = time()  # Start the timer to enforce a maximum wait time

    try:
        page_source = driver.page_source
        sleep(sleep_timer)
        new_page_source = driver.page_source
        difference = compare_pages(page_source, new_page_source)
        # check if page is fully loaded by comparing the change %
        while difference > THRESHOLD_DIFFERENCE:
            # Check for timeout
            if time() - start_time > MAX_WAIT_TIME:
                raise TimeoutError()

            sleep(sleep_timer)
            page_source = new_page_source
            new_page_source = driver.page_source
            difference = compare_pages(page_source, new_page_source)
            # Increment the sleep timer
            sleep_timer += SLEEP_INCREMENT
        return new_page_source

    except Exception as e:
        # TODO: Log or handle the exception as needed
        return None


def find_unsafe_data(page):
    """
    function checks for exposed credit cards and email addresses using regex
    :param page: the page to be checked
    :return: none
    """
    unsafe_data = {'emails': [], 'cards': []}
    email_regex = r'[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}'
    emails = re.findall(email_regex, page)
    if emails:
        unsafe_data['emails'] = emails
    # find cases where there are four numbers separated by either space, comma, or "-"
    credit_card_regex = r'\b(?:\d{4}[- ,]?){3}\d{4}\b'
    potential_credit_cards = re.findall(credit_card_regex, page)
    credit_cards = []
    for card in potential_credit_cards:
        # algorithm to check if a credit card is valid 
        if luhn.verify(card.replace(" ", "").replace("-", "").replace(",", "")):
            credit_cards.append(card)
    if credit_cards:
        unsafe_data['cards'] = credit_cards
    return unsafe_data


def generate_xpath(xpath):
    """
    Generates an XPath expression with case variations for all attribute values in a given XPath.

    Args:
        xpath (str): The input XPath with one or more attributes and values

    Returns:
        str: An XPath expression combining all case variations for each attribute value.
    """
    try:
        # Split the XPath by the '|' operator for multiple expressions
        expressions = xpath.split(' | ')

        # Process each individual XPath expression
        all_variations = []
        for expression in expressions:
            match = re.search(r"(.*?\[@\w+=')(.*?)('\])", expression)
            if not match:
                raise Exception(f"Invalid XPath format: {expression}. Ensure it includes an attribute with a value.")

            base_xpath, value, closing = match.groups()

            # Generate case variations for the current value
            variations = [
                value.lower(),
                value.upper(),
                value.capitalize()
            ]
            # Add the variations for this particular attribute
            all_variations.extend([f"{base_xpath}{variant}{closing}" for variant in variations])

        # Combine all variations into a single XPath using the '|' operator
        combined_xpath = ' | '.join(all_variations)
        return combined_xpath

    except Exception as e:
        print(f"Error: {e}")
        return ""


def is_url_file(url):
    """
    Method checks if the url leads to a file
    :param url: the url to check
    :return: true if url leads to a file, false otherwise.
    """
    try:
        parsed_url = urlparse(url)
        # Extract the path from the URL
        path = parsed_url.path
        # Check if the path has a file extension
        return bool(os.path.splitext(path)[1])  # Returns True if there's an extension
    except Exception as e:
        print(f"Error parsing URL: {e}")
        return False


def is_valid_url(url):
    """
    Method checks if url is valid
    :param url: the url to check
    :return: true - if url is valid, False otherwise
    """
    parsed = urlparse(url)
    return all([parsed.scheme, parsed.netloc])


def remove_all_params(url):
    """
    Method removes all parameters from the url
    :param url: the url to remove all parameters from
    :return: url without parameters
    """
    p = urlparse(url)
    return urlunparse(p._replace(query="", params=""))


def write_to_json(file_name, data):
    """
    Writes data to a JSON file, appending to existing data if the file exists.
    """
    try:
        report_data = []

        # Load existing data if file exists
        try:
            with open(file_name, "r") as file:
                report_data = json.load(file)
        except (FileNotFoundError, json.JSONDecodeError):
            pass  # File doesn't exist or is empty, start fresh

        report_data.extend(data)

        # Write updated data back to the file
        with open(file_name, "w") as file:
            json.dump(report_data, file, indent=4)
    except Exception as e:
        print(f"Error writing to JSON file: {e}")