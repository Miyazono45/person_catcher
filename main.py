import cv2 as cv, sys, json, time, threading, subprocess
import libs.personCounter as pc, libs.gui as gui, libs.esp32 as esp32, libs.mqtt as mqtt
import socket
from PyQt5 import QtCore, QtGui, QtWidgets

# config wrapper
with open("config.json") as f:
    config = json.load(f)


class Main():
    def __init__(self):
        self.isFullLoad = False
        self.lastAlarmTime = 0  # Add this line

        # try:
        #     self.espCon = esp32.ESP32Con()
        #     self.res = self.espCon.connect()
        #     self.isConnectedToESP = "Yes"
        # except Exception as err:
        #     print("Error in Initial Connect", err)
        #     self.isConnectedToESP = "No"
        #     self.res = "No"
        # finally:
        #     # start server
        #     # self.esp_ip = esp_server()
        #     print("Detection Started!")

        self.app = QtWidgets.QApplication(sys.argv)
        # FOR CLEANING UP
        # self.app.aboutToQuit.connect(self.cleanEvent)
        
        self.MainWindow = QtWidgets.QMainWindow()
        self.ui = gui.Ui_MainWindow()
        self.ui.setupUi(self.MainWindow)
        self.ui.labelMaxPerson.setText(str(config["maxPerson"])) # update label max person based on param
        # self.ui.labelIsArduino.setText(str(self.res['status'] if self.isConnectedToESP == "Yes" else self.res))
        self.ui.labelIsArduino.setText("YES")
        self.pcConfig = pc.PersonCounter(**config) # initialize pass argument to PersonCounter class first before use it
    
        # pass config to Updater
        self.threadPersonCounter = Updater(self.pcConfig)
        # when ImageUpdate data is updated, pass to updateGui()
        self.threadPersonCounter.ImageUpdate.connect(lambda img, pIn, pOut: self.updateGui(frame=img, pIn=pIn, pOut=pOut))
        # self.threadPersonCounter.start()
        self.ui.btnIsActive.clicked.connect(self.updateButton)
        self.updateButton()
        
        # call reconnectESP
        # self.stopEvent = threading.Event()
        # self.threadReconnect = threading.Thread(target=self.reconnectESP)
        # self.threadReconnect.start()
                
        self.MainWindow.show()
        sys.exit(self.app.exec_())
    
    # def reconnectESP(self):
    #     while not self.stopEvent.is_set():
    #         try:
    #             self.espCon = esp32.ESP32Con()
    #             self.resEspCon = self.espCon.connect()
    #             self.ui.labelIsArduino.setText("Yes")
    #             self.isConnectedToESP = "Yes"
    #             print(self.resEspCon)
    #         except Exception as err:
    #             print("Error in Initial Connect", err)
    #             self.ui.labelIsArduino.setText("No")
    #         finally:
    #             print("Reconnected")
    #             time.sleep(2)
    #     esp32.ESP32Con.sendCommand(self, "final")
    
    # def cleanEvent(self):
    #     self.stopEvent.set()
    #     self.threadReconnect.join()
        # event.accept()
    
    # function for updating GUI / Interface
    def updateGui(self, frame, pIn, pOut):
        self.ui.feeder.setPixmap(QtGui.QPixmap.fromImage(frame))
        self.ui.labelPersonIn.setText(pIn)
        # self.ui.labelPersonOut.setText(pOut)
        
        # SENDING THE SIGNAL TO ARDUINO FUNCTION =======================
        # get pIn value and check is it above maxPerson
        if int(pIn) > int(config["maxPerson"]):
            current_time = time.time()
            if current_time - self.lastAlarmTime > 4:  # 4 seconds delay
                self.isFullLoad = True
                print("ALARM ON")
                t = threading.Thread(target=myMQTT)
                t.start()
                self.lastAlarmTime = current_time
    
    # function for toggle button
    def updateButton(self):
        # if btn text is OFF, then call function stopThread() in class Updater
        if self.ui.btnIsActive.text() == "OFF":
            # print(self.ui.btnIsActive.text())
            self.threadPersonCounter.stopThread()
        elif self.ui.btnIsActive.text() == "ON":
            # print(self.ui.btnIsActive.text())
            self.threadPersonCounter.startThread()

def myMQTT():
    pSelf = mqtt.MQTT()
    pSelf.sendCommand("full")
    # mqtt.MQTT()

#  trying to optimize the image process in background
class Updater(QtCore.QThread):
    ImageUpdate = QtCore.pyqtSignal(QtGui.QImage, str, str)
    
    def __init__(self, pcConfig):
        super().__init__()
        self.pcConfig = pcConfig # get class PerconCounter with argument from config.json
        self.running = True
        
    def run(self):
        # self.aC.writeCommand("IN")
        try:
            while self.running:
                img, pIn, pOut = self.pcConfig.run()
                img = cv.cvtColor(img, cv.COLOR_BGR2RGB)
                convertToQT = QtGui.QImage(img.data, img.shape[1], img.shape[0], QtGui.QImage.Format_RGB888)
                picture = convertToQT.scaled(601, 361)
                self.ImageUpdate.emit(picture, pIn, pOut)
            
            # print("debug ")
        except Exception as err:
            print("Something Error : ", err)
            self.stopThread()
    
    def stopThread(self):
        self.running = False
        self.quit()
        self.wait()
    
    def startThread(self):
        self.running = True
        self.start()
        
if __name__ == "__main__":
    Main()
     

# GUNA GAGUNA
# # declare Person Catcher Function
    # updatePersonCatcher = pc.PersonCounter(**config)
    
    # def update_gui():
    #     # updater = updatePersonCatcher.run()
    #     try:
    #         img, pIn, pOut = updatePersonCatcher.run()
    #         img = cv.cvtColor(img, cv.COLOR_BGR2RGB)
    #         convertToQT = QtGui.QImage(img.data, img.shape[1], img.shape[0], QtGui.QImage.Format_RGB888)
    #         picture = QtGui.QPixmap.fromImage(convertToQT).scaled(601, 361)
    #         # Update GUI Components
    #         ui.feeder.setPixmap(picture)
    #         ui.labelPersonIn.setText(pIn)
    #         ui.labelPersonOut.setText(pOut)
    #         # ui.labelPersonIn.
    #     except:
    #         print("Something error")
    
    # def updateButton():
    #     # ui.btnIsActive.clicked.connect(ui.toggleUpdater)
        
    #     if ui.btnIsActive.text() == "OFF":
    #         print("BTN is OFF")
    #         timer.stop()
    #     else:
    #         print("BTN is ON")
    #         timer.start(20)
    
    # ui.btnIsActive.clicked.connect(updateButton)
    # # def trackIsOn():
    # #     try:
    # #         tOn = ui.toggleUpdater()
    # #         print("ui.ca = ", ui.ca)
    # #         print("ui.isProcessActive = ", ui.isProcessActive)
            
    # #         if ui.isProcessActive and ui.ca == True:
    # #             timer.start(20)
    # #         elif not ui.isProcessActive:
    # #             timer.stop()
    # #     except:
    # #         print("Something error again")
    
    # # timer base
    # timer = QtCore.QTimer()
    # # timerIsON = QtCore.QTimer()
    # # connect timer to function to change frame
    # timer.timeout.connect(update_gui)
    # # timerIsON.timeout.connect(updateButton)
    # timer.start(20)
    # # timerIsON.start(20)
    
    
    # ui.feeder.setPixmap(QtGui.QPixmap("C:/Users/Naufal/Pictures/Screenshots/Screenshot 2024-06-12 010626.png"))
    # Call Person Counter first to get frame
    # gui.run(config)