#
# from flask import Flask, request, jsonify
# from threading import Thread
# from datetime import datetime, timezone
# app = Flask(__name__)
#
#
# @app.route('/endpoint', methods=['POST'])
# def receive_data():
#     # 接收 JSON 数据
#     data = request.get_json()
#     current_time = datetime.now(timezone.utc).timestamp()
#     send_time = datetime.fromisoformat(data[-1]['timestamp']).timestamp()
#     communication_time = current_time - send_time
#
#     # current_time = datetime.now().timestamp()
#
#     # #print("Received data:", data)
#     print("communication_time:", communication_time)
#     # 打印接收到的数据
#     #print("Received data:", data)
#
#     # 返回成功响应
#     return jsonify({"status": "success", "message": "Data received"}), 200
#
#
# if __name__ == "__main__":
#     # 运行服务器在特定端口
#     app.run(host='0.0.0.0', port=40000)

from flask import Flask, request, jsonify
import os

app = Flask(__name__)


@app.route('/upload_video', methods=['POST'])
def upload_video():
    # 检查请求中是否包含文件
    if 'video' not in request.files:
        return jsonify({"status": "error", "message": "No video file in request"}), 400

    video_file = request.files['video']

    # 定义保存路径
    save_path = os.path.join("uploads", video_file.filename)
    os.makedirs("uploads", exist_ok=True)

    # 保存文件
    video_file.save(save_path)

    return jsonify({"status": "success", "message": "Video received", "path": save_path}), 200


if __name__ == "__main__":
    # 启动服务器
    app.run(host='0.0.0.0', port=40000)




if __name__ == "__main__":
    server_url = 'http://192.168.0.237:40003/upload_video'
    file_path = 'sample.mp4'  # 视频文件的路径
    send_video(file_path, server_url)
