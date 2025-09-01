
import cv2
import aiohttp
import asyncio
import time


class CameraDataSender:
    def __init__(self):
        self.counter = {'times': 0, 'total_time': 0}

    async def send_data(self, frame):
        url = 'http://192.168.0.237:40000/endpoint'
        connector = aiohttp.TCPConnector(keepalive_timeout=60)

        async with aiohttp.ClientSession(connector=connector) as session:
            try:
                # 将帧数据编码为 JPEG 格式
                _, buffer = cv2.imencode('.jpg', frame, [cv2.IMWRITE_JPEG_QUALITY, 100])
                data_bytes = buffer.tobytes()

                start_time = time.perf_counter()
                async with session.post(url, data=data_bytes) as response:
                    end_time = time.perf_counter()
                    if response.status == 200:
                        total_time = end_time - start_time  # 计算数据传输的总时间
                        self.counter['times'] += 1
                        self.counter['total_time'] += total_time
                        print('average_time:', (self.counter['total_time'] / self.counter['times'])*1000)
                        print('frame:', (self.counter['times']) )

                        resp_text = await response.text()
                        print(f"服务器响应：{resp_text}")
                    else:
                        print(f"发送数据失败，状态码：{response.status}")
            except Exception as e:
                print(f"发送数据时发生异常：{e}")


async def main():
    # 初始化摄像头
    cap = cv2.VideoCapture(0)  # 使用默认摄像头
    cap.set(cv2.CAP_PROP_FRAME_WIDTH, 1920)  # 设置宽度为 1920
    cap.set(cv2.CAP_PROP_FRAME_HEIGHT, 1080)  # 设置高度为 1080
    cap.set(cv2.CAP_PROP_FPS, 30)  # 尝试设置摄像头帧率为 30 FPS

    if not cap.isOpened():
        print("无法打开摄像头")
        return

    sender = CameraDataSender()

    start_time = time.time()  # 记录程序开始运行的时间

    try:
        while time.time() - start_time < 120:  # 运行两分钟
            ret, frame = cap.read()  # 读取摄像头帧
            if not ret:
                print("无法读取摄像头帧")
                break

            # 发送帧数据并等待完成
            await sender.send_data(frame)

    except KeyboardInterrupt:
        print("用户中断")

    finally:
        # 释放摄像头资源
        cap.release()
        cv2.destroyAllWindows()  # 确保关闭所有 OpenCV 窗口

# 运行异步主函数
asyncio.run(main())
