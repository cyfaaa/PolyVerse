import omni.ext
import asyncio
import cv2
import numpy as np
from aiohttp import web

class VideoReceiverExtension(omni.ext.IExt):
    def on_startup(self, ext_id):
        print("[VideoReceiverExtension] Startup")
        # 创建接收服务器任务
        self._server_task = asyncio.ensure_future(self.start_server())

    def on_shutdown(self):
        print("[VideoReceiverExtension] Shutdown")
        # 取消服务器任务
        if self._server_task:
            self._server_task.cancel()

    async def start_server(self):
        """启动接收服务器，监听来自客户端的视频帧数据"""
        async def handle_frame_request(request):
            try:
                # 获取POST请求中的二进制数据
                data = await request.read()
                # 将二进制数据转换为 NumPy 数组
                # np_arr = np.frombuffer(data, np.uint8)
                # # 解码为图像
                # frame = cv2.imdecode(np_arr, cv2.IMREAD_COLOR)
                if frame is not None:
                    # 显示图像帧
                    # cv2.imshow('Received Frame', frame)
                    # cv2.waitKey(1)  # 允许 OpenCV 显示窗口进行刷新
                    print("Success to decode frame.")
                else:
                    print("Failed to decode frame.")

                # 返回响应
                return web.Response(text="Frame received successfully")
            except Exception as e:
                print(f"Error handling frame request: {e}")
                return web.Response(status=500, text="Error occurred")

        # 创建 web 应用并设置路由
        app = web.Application()
        app.router.add_post('/receive_frame', handle_frame_request)

        # 启动服务器
        runner = web.AppRunner(app)
        await runner.setup()
        site = web.TCPSite(runner, '0.0.0.0', 40000)
        print("[VideoReceiverExtension] Starting server on port 40000")  # 更新端口打印信息
        await site.start()

        # 使服务器保持运行状态
        try:
            while True:
                await asyncio.sleep(3600)
        except asyncio.CancelledError:
            print("[VideoReceiverExtension] Server task cancelled, shutting down")
            await runner.cleanup()
            cv2.destroyAllWindows()  # 关闭所有 OpenCV 窗口

