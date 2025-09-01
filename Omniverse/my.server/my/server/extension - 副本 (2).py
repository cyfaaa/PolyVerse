from flask import Flask, request, jsonify
from threading import Thread
from datetime import datetime, timezone

app = Flask(__name__)

@app.route('/endpoint', methods=['POST'])
def receive_data():
    # 接收 JSON 数据
    data = request.get_json()
    current_time = datetime.now(timezone.utc).timestamp()
    send_time = datetime.fromisoformat(data[-1]['timestamp']).timestamp()
    communication_time = current_time - send_time

    
    current_time = datetime.now().timestamp()


    # #print("Received data:", data)
    print("communication_time:", communication_time)
    
    # 返回成功响应
    return jsonify({"status": "success", "message": "Data received"}), 200

def run_flask():
    # 运行服务器在特定端口
    app.run(host='0.0.0.0', port=40000)

# 启动Flask服务器线程
flask_thread = Thread(target=run_flask)
flask_thread.daemon = True
flask_thread.start()
