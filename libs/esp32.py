import requests, json

class ESP32Con:
    def __init__(self):
        pass
    
    def sendCommand(self, command):
        self.baseUrl = "http://192.168.234.78/pushCommand"
        self.response = requests.get(f"{self.baseUrl}", params={'command': command})
        # print(self.response)
        # self.jsonParser = json.loads(self.response.text)
        return f"{command} sented!"
    
    def connect(self):
        self.resConnect = requests.get("http://192.168.234.78/getStatus")
        self.jsonParser = json.loads(self.resConnect.text)
        return self.jsonParser
        