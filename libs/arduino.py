import serial.tools.list_ports
import time

class ArduinoCon:
    def __init__(self):
        # ARDUINO
        self.ports = serial.tools.list_ports.comports()
        self.serialInst = serial.Serial()
        self.portsList = []
        
        
        # Get is Arduino is available
        isCon = False
        try:
            for port in self.ports:
                if "Arduino" in port.description or "CH340" in port.description:
                    isCon = True

            if not isCon:
                return False
                # raise RuntimeError("No Port is Detected")
        except:
            print("error in detecting port")
            
        # print(isCon)
        for one in self.ports:
            self.portsList.append(one)
            print(str(one))
        # self.connect()

    # def declarePort(self):
        
    
    def connect(self):
        com = input("Select COM Port by Number only : ")
        
        # filter that only show COM Port
        for i in range(len(self.portsList)):
            # print(self.portsList[i].device)
            if str(self.portsList[i].device).startswith("COM" + str(com)) :
                use = "COM" + str(com)
                # print("masuk")

        self.serialInst.baudrate = 9600
        try:
            self.serialInst.port = use
            self.serialInst.open()
        except:
            print("Wrong Port COM")
            self.connect()
            
    
    def writeCommand(self, command):
        self.serialInst.write(str(command).encode('utf-8'))
        # time.sleep(0.5)

if __name__ == "__main__":
    ArduinoCon()