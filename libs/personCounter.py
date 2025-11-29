import math, time, threading
import cv2 as cv
import cvzone

from ultralytics import YOLO
from collections import Counter
from libs.sorts import *
# import sort
import numpy as np
from statistics import mode

import torch
from libs.iou import intersection_over_union

# # Width height of canvas
# widthFrame = 1280
# heightFrame = 720

# # Change if needed
# limitLine = [220, 300, 800, 300] #xyxy
# yThreshold = int(heightFrame*.6) # where (y-axis) line should be put
# thresholdLimit = 20 # how far line can detect
# maxPerson = 3
# capture = cv.VideoCapture("../test/test.mp4") #0 if using WEBCAM
# mask = cv.imread("../mask/mask.jpg")

# limitDirectionArr = 10

# Utils
counterIn = []
counterOut = []
startTrue = 0
# REFINE LATER PLEASE
directionDict = dict()
resDirectionArr = dict()
emaCollection = dict() #xc, [emaValue], [limitDirectionArr]
# emaCollection = dict() #yc, [emaValue], [limitDirectionArr]

# Tracker
tracker = Sort(max_age=20, min_hits=3, iou_threshold=.3)

# capture = cv.VideoCapture(0)

# model = torch.hub.load('ultralytics/yolov5', 'yolov5s')

className = ["person", "bicycle", "car", "motorbike", "aeroplane", "bus", "train", "truck", "boat", "traffic light", "fire hydrant", "stop sign", "parking meter", "bench", "bird", "cat", "dog", "horse", "sheep", "cow", "elephant", "bear", "zebra", "giraffe", "backpack", "umbrella", "handbag", "tie", "suitcase", "frisbee", "skis", "snowboard", "sports ball", "kite", "baseball bat", "baseball glove", "skateboard", "surfboard", "tennis racket", "bottle", "wine glass", "cup", "fork", "knife", "spoon", "bowl", "banana", "apple", "sandwich", "orange", "broccoli", "carrot", "hot dog", "pizza", "donut", "cake", "chair", "sofa", "pottedplant", "bed", "diningtable", "toilet", "tvmonitor", "laptop", "mouse", "remote", "keyboard", "cell phone", "microwave", "oven", "toaster", "sink", "refrigerator", "Look", "clock", "vase", "scissors", "teddy bear", "hair drier", "toothbrush" ]

class PersonCounter():
    def __init__(self, widthFrame, heightFrame, limitLine, thresholdLimit, maxPerson, isWebcam, capture, mask, model, nms_iou_threshold, nms_threshold, limitDirectionArr, webcamNumber, mqttClientID, mqttTopic):
        self.widthFrame = widthFrame
        self.heightFrame = heightFrame
        self.limitLine = limitLine
        self.thresholdLimit = thresholdLimit
        self.maxPerson = maxPerson
        self.isWebcam = isWebcam
        self.capture = capture
        self.mask = mask
        self.inModel = model
        self.nms_iou_threshold = nms_iou_threshold
        self.nms_threshold = nms_threshold
        self.limitDirectionArr = limitDirectionArr
        self.webcamNumber = webcamNumber
        self.mqttTopic = mqttTopic
        self.mqttClientID = mqttClientID
        
        # set capture for OpenCV
        if self.isWebcam == False:
            self.cvCapture = cv.VideoCapture(self.capture)
        else:
            self.cvCapture = cv.VideoCapture(self.webcamNumber, cv.CAP_DSHOW)
        
        print(self.isWebcam)
        self.cvCapture.set(3, self.widthFrame)
        self.cvCapture.set(4, self.heightFrame)
        
        self.model = YOLO(self.inModel)

    def truncate(self, number, digits) -> float:
        # Improve accuracy with floating point operations, to avoid truncate(16.4, 2) = 16.39 or truncate(-1.13, 2) = -1.12
        numberSplit = str(number).split('.')
        if (len(numberSplit) != 1): 
            if len(numberSplit[1]) <= digits:
                return number
            stepper = 10.0 ** digits
            return math.trunc(stepper * number) / stepper
        
        return number
    def nms(self, bboxes, iou_threshold, threshold, box_format="corners"):
        """
        Does Non Max Suppression given bboxes

        Parameters:
            bboxes (list): list of lists containing all bboxes with each bboxes
            specified as [class_pred, prob_score, x1, y1, x2, y2]
            iou_threshold (float): threshold where predicted bboxes is correct
            threshold (float): threshold to remove predicted bboxes (independent of IoU) 
            box_format (str): "midpoint" or "corners" used to specify bboxes

        Returns:
            list: bboxes after performing NMS given a specific IoU threshold
        """

        assert type(bboxes) == list

        bboxes = [box for box in bboxes if box[1] > threshold]
        bboxes = sorted(bboxes, key=lambda x: x[1], reverse=True)
        bboxes_after_nms = []

        while bboxes:
            chosen_box = bboxes.pop(0)

            bboxes = [
                box
                for box in bboxes
                if box[0] != chosen_box[0]
                or intersection_over_union(
                    torch.tensor(chosen_box[2:]),
                    torch.tensor(box[2:]),
                    box_format=box_format,
                )
                < self.nms_iou_threshold
            ]

            bboxes_after_nms.append(chosen_box)

        return bboxes_after_nms

    model = torch.hub.load('ultralytics/yolov5', 'yolov5s')
    def run(self):
        counterIn = []
        isTrue, frame = self.cvCapture.read()
        # res = model(frame, stream=True, verbose=False)
        mask = cv.imread(self.mask)
        imgRegion = cv.bitwise_and(frame, mask)
        res = self.model(imgRegion, stream=True, verbose=False) #imgRegion
            
        # Prepare for tracker
        detections = np.empty((0,5))
            
        # cv.line(frame, (self.limitLine[0], self.limitLine[1]), (self.limitLine[2], self.limitLine[3]), (0, 255, 255), thickness=3)
        # cv.line(frame, (limitLine[0]-thresholdLimit, limitLine[1]-thresholdLimit), (limitLine[2]+thresholdLimit, limitLine[3]+thresholdLimit), (255, 255, 0), thickness=3)
        # We add tracker first to each person
        for result in res:
            boundarys = result.boxes
                
            # Collect data to pass in NMS
            bboxes = []
            iou_threshold = self.nms_iou_threshold
            nmsThreshold = self.nms_threshold
            for perBox in boundarys :
                temp = []
                temp.append(className[int(perBox.cls)])
                temp.append(perBox.conf.item())
                x1, y1, x2, y2 = perBox.xyxy[0]
                temp.append(x1.item())
                temp.append(y1.item())
                temp.append(x2.item())
                temp.append(y2.item())
                bboxes.append(temp)
                
            nms_box = self.nms(bboxes=bboxes, iou_threshold=iou_threshold, threshold=nmsThreshold)
            
            
            for nmsDBox in nms_box: #class, conf, xyxy
                x1, y1, x2, y2 = int(nmsDBox[2]), int(nmsDBox[3]), int(nmsDBox[4]), int(nmsDBox[5])
            
                # Center Circle
                xc, yc = int((x2+x1)/2), int((y1+y2)/2)
                # cv.rectangle(frame, (int(x1), int(y1)), (int(x2), int(y2)), (0, 50, 50), thickness=2)
                cv.circle(frame, (int(xc), int(yc)), 3, (0, 50, 50), -1)
                
                # Classname
                cls = nmsDBox[0]
                
                if cls == "person":
                    tempArr = np.array([x1,y1,x2,y2,nmsDBox[1]])
                    detections = np.vstack((detections, tempArr))
                
        # Update Tracker
        resultTrack = tracker.update(detections)
        
        # Exponential Moving Average variable
        # emaCollection = dict()
        # emaValue = 0
        
        # Add Boundary box and count the boxes
        for perTrack in resultTrack:
            x1, y1, x2, y2, id = perTrack
            x1, y1, x2, y2 = int(x1), int(y1), int(x2), int(y2)
            xc, yc = int((x2+x1)/2), int((y1+y2)/2)
            
            cv.rectangle(frame, (int(x1), int(y1)), (int(x2), int(y2)), (255,122,122), thickness=3)
            cv.circle(frame, (int(xc), int(yc)), 3, (255,122,122), -1)
            # cvzone.putTextRect(frame, f'{id}', (x1, y1-15), scale=.85, thickness=1)
            
            # APPLYING EXPONENTIAL MOVING AVERAGE FOR SMOOTHING Y-AXIS VALUE =============================>
            # THIS SMOOTHING NEED FOR GET BETTER FOR FIND DIRECTION IN THE NEXT PROCESS
            # ref : https://aleksandarhaber.com/exponential-moving-average-in-pandas-and-python/
            time_period = 30 # moving average window
            alpha = 2/(time_period+1) # smoothing factor
                    
            # add xc and emaValue to emaCollection
            if (id not in emaCollection.keys()):
                # add initial EMA if EMA isn't declare
                emaValue = xc
                emaCollection.update({id: [self.truncate(xc, 1), [self.truncate(emaValue, 1)], []]}) # [yc, [emaValueLast], [bool]]
            elif (id in emaCollection.keys()):
                # compute EMA
                emaValue = alpha * emaCollection[id][0] + (1-alpha) * emaCollection[id][1][0]
                
                # adding value to emaCollection
                emaCollection[id][0] = (self.truncate(xc, 1))
                # set limit emaCollectionValue to 2 only
                # this function is for compare is newEmaValue < lastEmaValue
                if (len(emaCollection[id][1]) != 2):
                    emaCollection[id][1].append(self.truncate(emaValue, 1))
                else : 
                    emaCollection[id][1].pop(0)
                    emaCollection[id][1].append(self.truncate(emaValue, 1))
            
                # set limit emaCollectionBool to limitDirectionArr
                # this function is for determine person direction
                if (len(emaCollection[id][2]) != self.limitDirectionArr):
                    doTrue = True if emaCollection[id][1][0] < emaCollection[id][1][1] else False
                    emaCollection[id][2].append(doTrue)
                else : 
                    doTrue = True if emaCollection[id][1][0] < emaCollection[id][1][1] else False
                    emaCollection[id][2].pop(0)
                    emaCollection[id][2].append(doTrue)
                
            # FIND DIRECTION PERSON ======================================>
            # we store x-axis value to array and find average value is increase or decrease
            # if it increase, then count it. else, don't count
            count = Counter(emaCollection[id][2])
            
            # we need find mean/average
            isIn = "none" #default value
            try:
                if (count[True] < count[False]):
                    isIn = "IN"
                else:
                    isIn = "OUT"
            except:
                print("Err")
                
            # if person is "in", then
            # if (isIn == "IN"):
            cvzone.putTextRect(frame, f'HUMAN : {nmsDBox[1]:.2f}', (x1+20, y1-15), scale=1.5, thickness=2, colorT=(0,0,0), colorR=(0,255,0))
            # elif (isIn == "OUT"):
                # cvzone.putTextRect(frame, f'HUMAN : {nmsDBox[1]:.2f}', (x1+25, y1-15), scale=1.5, thickness=2, colorT=(255,255,255), colorR=(0,0,255))                
            
            # Detect if center circle is cross the line
            # xD = int(self.limitLine[0]-self.thresholdLimit) < xc < int(self.limitLine[2]+self.thresholdLimit)
            # yD = int(self.limitLine[1]-self.thresholdLimit) < yc < int(self.limitLine[3]+self.thresholdLimit)
            
            # xD = int(self.limitLine[0]-self.thresholdLimit) < xc < int(self.limitLine[2]+self.thresholdLimit)
            # yD = int(self.limitLine[1]-self.thresholdLimit) < yc < int(self.limitLine[3]+self.thresholdLimit)
            
            # if xD and yD:
            #     if id not in counterIn:
            #         counterIn.append(id)
            
            current_ids = [int(perTrack[4]) for perTrack in resultTrack]
            counterIn = list(set(current_ids))
            # print("Xc: ", xc, " Yc: ", yc)
            # if xD and yD and isIn == "IN":
            #     if counterIn.count(id) == 0: #if person in list counterIn
            #             counterIn.append(id) 
            # elif xD and yD and isIn == "OUT":
            #     if counterOut.count(id) == 0: #if person in list counterOut
            #             counterOut.append(id)   

        return frame, str(len(counterIn)), str(len(counterOut))
        # cvzone.putTextRect(frame, f'{len(counterIn)}', (25, 35), scale=3, thickness=2, colorR=(243, 39, 63), colorT=(255,245,255))
















# DEPRECATED =========================
            # # add yc and emaValue to emaCollection
            # if (id not in emaCollection.keys()):
            #     # add initial EMA if EMA isn't declare
            #     emaValue = yc
            #     emaCollection.update({id: [self.truncate(yc, 1), [self.truncate(emaValue, 1)], []]}) # [yc, [emaValueLast], [bool]]
            # elif (id in emaCollection.keys()):
            #     # compute EMA
            #     emaValue = alpha * emaCollection[id][0] + (1-alpha) * emaCollection[id][1][0]
                
            #     # adding value to emaCollection
            #     emaCollection[id][0] = (self.truncate(yc, 1))
            #     # set limit emaCollectionValue to 2 only
            #     # this function is for compare is newEmaValue < lastEmaValue
            #     if (len(emaCollection[id][1]) != 2):
            #         emaCollection[id][1].append(self.truncate(emaValue, 1))
            #     else : 
            #         emaCollection[id][1].pop(0)
            #         emaCollection[id][1].append(self.truncate(emaValue, 1))
            
            #     # set limit emaCollectionBool to limitDirectionArr
            #     # this function is for determine person direction
            #     if (len(emaCollection[id][2]) != self.limitDirectionArr):
            #         doTrue = True if emaCollection[id][1][0] < emaCollection[id][1][1] else False
            #         emaCollection[id][2].append(doTrue)
            #     else : 
            #         doTrue = True if emaCollection[id][1][0] < emaCollection[id][1][1] else False
            #         emaCollection[id][2].pop(0)
            #         emaCollection[id][2].append(doTrue)
  
# DEBUG
# print("YC : ", emaCollection,)
# print("-----------------")
# print(emaCollection)
# print(resDirectionArr)
# print("")
# cv.imshow("Cam", imgRegion)
# print("=================================")
# print(len(counterIn))

# cv.imshow("Cam", frame)
# cv.waitKey(0) #DEBUG ONLY
# cv.waitKey(1)
        
# capture.release()
# cv.destroyAllWindows()

# GUNA GAGUNA
#     x1, y1, x2, y2 = int(x1), int(y1), int(x2), int(y2)
        #     cv.rectangle(frame, (x1, y1), (x2, y2), (255, 255, 0), 2 )
 #     # Confidence
        #     confidence = math.ceil((boundaryBox.conf[0] * 100)) / 100
        #     cvzone.putTextRect(frame, f'{className[int(cls)]} {confidence}', (x1, y1-15), scale=.65, thickness=1)
            
            # YAYAYA ===================
            # # Left Threshold
            # cv.rectangle(frame, (thresLeft, 0), (thresLeft-2, int(heightFrame-1)), (0, 0, 255), thickness=-1) #-2 is just for thickness only
            # # Right Threshold
            # cv.rectangle(frame, (thresRight, 0), (thresRight+2, int(heightFrame-1)), (0, 0, 255), thickness=-1) 
            
            # # If circle is in threshold and is person
            # if (xc>thresLeft) and (xc<thresRight) and (className[int(cls)] == "person"):
            #     cv.rectangle(frame, (thresLeft, 0), (thresLeft-2, int(heightFrame-1)), (0, 255, 0), thickness=-1) #-2 is just for thickness only
            #     cv.rectangle(frame, (thresRight, 0), (thresRight+2, int(heightFrame-1)), (0, 255, 0), thickness=-1) 
            #     counter+=1 if is_quit == True else + 0
            #     is_quit = False
            
            # # quiting is_quit
            # if not(xc>thresLeft) or not(xc<thresRight) and (className[int(cls)] == "person"):
            #     is_quit = True
            
            # # Is In?
            # if (int(yThreshold-50)<yc<int(yThreshold+50)) and (className[int(cls)]):
            #     cv.rectangle(frame, (0, yThreshold), (int(widthFrame-1), yThreshold), (0, 255, 255), thickness=2)
            #     counter+=1 if is_quit == True else + 0
            #     # strCommand = "IN"
                
            #     if (counter > maxPerson):
            #         threading.Thread(target=gateSendCommand, args=(True, "FULL",), daemon=True).start()
            #     else : 
            #         threading.Thread(target=gateSendCommand, args=(True, "IN",), daemon=True).start()
                    
            #     is_quit = False
            
            # # quiting is_quit
            # if not(int(yThreshold-30)<yc<int(yThreshold)) and (className[int(cls)]):
            #     is_quit = True
            

# class UtilArray:
#     def __init__(self, arr, varToAppend=0, limitArr=[]):
#         self.limitIsIn = limitArr
#         self.arr = arr
#         self.varToAppend = varToAppend
#         self.defaultLoopableArray = directionDict
#         # self.checkIsInDict()
        
#     def appendWhenLimit(self, whatForAppend, isDict=True):
#         if (isDict):
#             if (len(self.arr[id]) != self.limitIsIn): #we need limit when append in dict
#                 self.arr[id].append(whatForAppend)
#             else: #delete first value and append in last
#                 self.arr[id].pop(0)
#                 self.arr[id].append(whatForAppend)
#         else:
#             if (len(self.arr) != self.limitIsIn): #we need limit when append in dict
#                 self.arr.append(whatForAppend)
#             else: #delete first value and append in last
#                 self.arr.pop(0)
#                 self.arr.append(whatForAppend)
    
#     def checkIsInDict(self, sId):
#         # we store y-axis value to array and find average value is increase or decrease
#         # if it increase, then count it. else, don't count
#         if (sId not in self.arr): #if id is not in dict
#             self.arr.update({sId : [self.varToAppend]})
#         elif (sId in self.arr):
#             if (self.varToAppend not in self.arr) : #if value is not in specific dict
#                 self.appendWhenLimit(self.varToAppend)
    
#     def checkDirection(self, sId):
#         # Create dict first
                
#         # if current value is less than value[+1], then it's in
#         temp = 0
#         isIn = False
#         for index, val in enumerate(self.defaultLoopableArray):
#             if (temp - val < 0):
#                 # isIn = True
#                 self.appendWhenLimit(whatForAppend=True, isDict=True)
#             elif (temp - val > 0):
#                 self.appendWhenLimit(whatForAppend=False, isDict=True)
#                 # isIn = False
#             temp = val 

# dicDirection = UtilArray(arr=directionDict, varToAppend=yc, limitArr=limitDirectionArr)
        # dicIsIn = UtilArray(arr=resDirectionArr, varToAppend=yc, limitArr=limitDirectionArr)
        # resW = dicDirection.checkIsInDict(sId=id)
        # resT = dicIsIn.checkDirection(sId=id)
        # print(resT)
        

# dict = [[value], [is in?]]
        # if (id not in directionDict.keys()): #if id is not in dict
        #     # we need to find direction, if current value < next value, then it's "IN"
        #     directionDict.update({id : [[truncate(emaValue, 1)], [1 if startTrue < truncate(emaValue, 1) else 0]]})
        #     startTrue = truncate(emaValue, 1)
        # elif (id in directionDict.keys()):
        #     if (truncate(emaValue, 1) not in directionDict[id][0]) : #if value is not in specific dict
        #         if (len(directionDict[id][0]) != limitDirectionArr): #if length array isn't react maximum
        #             directionDict[id][0].append(truncate(emaValue, 1))
        #             print(startTrue)
        #             directionDict[id][1].append(1 if startTrue < truncate(emaValue, 1) else 0) # find direction
        #             startTrue = truncate(emaValue, 1)
        #         else: #delete first value and append in last
        #             directionDict[id][0].pop(0)
        #             directionDict[id][1].pop(0)
        #             # print("startTrue: ", startTrue, " emaValue: ", emaValue)
        #             directionDict[id][0].append(truncate(emaValue, 1))
        #             directionDict[id][1].append(1 if startTrue < truncate(emaValue, 1) else 0) # find direction
        #             startTrue = truncate(emaValue, 1)
        # else:
        #     print("another wrong")
        # moder = mode(directionDict[id][1])

# className = ["person", "bicycle", "car", "motorbike", "aeroplane", "bus", "train", "truck", "boat", "traffic light", "fire hydrant", "stop sign", "parking meter", "bench", "bird", "cat", "dog", "horse", "sheep", "cow", "elephant", "bear", "zebra", "giraffe", "backpack", "umbrella", "handbag", "tie", "suitcase", "frisbee", "skis", "snowboard", "sports ball", "kite", "baseball bat", "baseball glove", "skateboard", "surfboard", "tennis racket", "bottle", "wine glass", "cup", "fork", "knife", "spoon", "bowl", "banana", "apple", "sandwich", "orange", "broccoli", "carrot", "hot dog", "pizza", "donut", "cake", "chair", "sofa", "pottedplant", "bed", "diningtable", "toilet", "tvmonitor", "laptop", "mouse", "remote", "keyboard", "cell phone", "microwave", "oven", "toaster", "sink", "refrigerator", "Look", "clock", "vase", "scissors", "teddy bear", "hair drier", "toothbrush" ]