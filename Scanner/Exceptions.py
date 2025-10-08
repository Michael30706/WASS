class WassException(Exception):
    def __init__(self):
        super()


class InvalidTime(WassException):
    def __init__(self, obj):
        super()
        self.obj = obj

    def what(self):
        return f'Invalid time in {self.obj}'


class SuspectedBotActivity(WassException):
    def __init__(self):
        super()

    def what(self):
        return f'Google has detected a bot activity'
