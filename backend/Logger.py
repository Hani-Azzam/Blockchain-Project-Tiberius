from datetime import datetime
from constants import LOGS_FILE_PATH

class Logger:
    def __init__(self):
        self.file = open(LOGS_FILE_PATH, 'a')
    def log(self, str):
        # Getting the current date and time
        dt = datetime.now()
        formatted_datetime_string = dt.strftime("%Y-%m-%d %H:%M:%S")
        self.file.writelines(formatted_datetime_string + ':' + str + '\n')
        self.file.flush()