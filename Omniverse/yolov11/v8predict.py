from time import sleep

# from predict_webcram import frame
from ultralytics import YOLO


#model = YOLO("/home/dubx/Projects/yolov11/model/best2.pt")
model = YOLO("/home/dubx/Projects/yolov11/model/yolov8n.pt")



imgsource = "/home/dubx/Projects/LLaVA-SM/VQA/images"


results = model.predict(imgsource, imgsz=640, conf=0.6, save=False)
