import paho.mqtt.client as mqtt
import socket, time, json

with open("config.json") as f:
    config = json.load(f)

class MQTT():
    def __init__(self):
        self.mqttBroker = "mqtt.eclipseprojects.io"
        self.client = mqtt.Client(str(config["mqttClientID"]))
        self.client.connect(self.mqttBroker)

        # while True:
        #     self.client.publish("ThisIP", str(socket.gethostbyname(socket.getfqdn())))
        #     print("Published IP " + str(socket.gethostbyname(socket.getfqdn())) + " to Topic ThisIP")
        #     time.sleep(1)
    
    def sendCommand(self, command):
        # print(str(config["mqttTopic"]), str(config["mqttClientID"]))
        self.client.publish(str(config["mqttTopic"]), command)
        # print("Passed command : " + command + " to " + str(config["mqttTopic"]))