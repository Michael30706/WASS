# WASS - Web Application Security Scanner

**WASS** is a comprehensive web application security scanner that crawls websites, identifies potential vulnerabilities, and generates detailed reports. It is designed to help developers, security analysts, and penetration testers identify common security issues like SQL Injection, Cross-Site Scripting (XSS) and more.

## Features

- **Web Crawling and Mapping**: Automatically discovers and maps all links on a target website, including hidden pages.
- **Security Testing**: Performs various security checks, including:
  - **SQL Injection (SQLi)**: Tests for vulnerabilities by injecting SQL queries and analyzing the responses.
  - **Cross-Site Scripting (XSS)**: Detects XSS vulnerabilities by injecting scripts into form fields and analyzing page behaviors.
  - **CSRF** : Detects CSRF by scanning the http headers.
  - **SSRF** : Detects SSRF by injecting payloads into the http requests.
- **Configuration**: Customizable scanning options to adjust precision, speed, and other parameters.
- **Traffic Capture**: Utilizes Selenium and Scapy to capture HTTP requests and responses during scanning.

## How It Works

1. **Website Verification**: The scanner starts by verifying the target website's accessibility and protocol (HTTP/HTTPS).
2. **Web Crawling**: It uses a spider to crawl the website, mapping all accessible links and gathering information.
3. **Traffic Analysis**: Selenium and Scapy capture HTTP traffic to analyze request and response patterns.
4. **Security Testing**: WASS runs tests for various vulnerabilities, injecting code where necessary and monitoring responses for signs of weaknesses.
5. **Report Generation**: Results are compiled into detailed reports, showing which parts of the site are vulnerable and recommendations for mitigation.

## Requirements

- **Python 3.x**
- **Selenium**: For automated browser interactions.
- **Scapy**: For network traffic analysis.
- **ReportLab** (optional): For PDF report generation (Feature canceled).
- **BeautifulSoup**: For parsing HTML content.
