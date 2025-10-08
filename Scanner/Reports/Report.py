class Report:
    def __init__(self, url, raw_request, response, level, certainty):
        self.url = url
        self.raw_request = raw_request
        self.response = response
        self.level = level
        self.certainty = certainty

    def get_json(self):
        report = {'url': self.url, 'raw_request': self.raw_request, 'response': self.response, 'level': self.level,
                  'certainty': self.certainty}
        return report


class InjectionReport(Report):
    def __init__(self, url, raw_request, response, level, certainty, payload):
        super().__init__(url, raw_request, response, level, certainty)
        self.payload = payload

    def get_json(self):
        report = super().get_json()
        report['payload'] = self.payload
        return report


"""
Report <-- InjectionReport <-- SQLI, XSS, SSRF, OSI
Report <-- CSRF
"""
