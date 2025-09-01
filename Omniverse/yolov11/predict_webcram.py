
import cv2

# 打开摄像头（设备索引为 0，如果有多个摄像头，尝试 1、2 等索引）
cap = cv2.VideoCapture(0)
cap.set(cv2.CAP_PROP_FRAME_WIDTH, 1920)
cap.set(cv2.CAP_PROP_FRAME_HEIGHT, 1080)

# 检查摄像头是否打开成功
if not cap.isOpened():
    print("无法打开摄像头")
    exit()

# 读取一帧
ret, frame = cap.read()
if ret:
    # 保存图片到本地
    cv2.imwrite("captured_image.jpg", frame)
    print("图片已保存为 'captured_image.jpg'")
else:
    print("无法捕获图像")

# 释放摄像头资源
cap.release()
