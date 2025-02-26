import network
import socket
from time import sleep
from picozero import pico_temp_sensor, pico_led
import machine

# ======== 引入 LCD1602 库，并配置 I2C1 ========
from machine import Pin, I2C
from lcd1602 import LCD1602

# 初始化 I2C (使用 I2C1, scl=Pin(7), sda=Pin(6), 400kHz)
i2c = I2C(1, scl=Pin(7), sda=Pin(6), freq=400000)

# 初始化 LCD1602, 2行16列
d = LCD1602(i2c, 2, 16)
d.display()   # 打开显示
d.clear()     # 先清屏

# 你的 Wi-Fi 信息
ssid = 'hihi'
password = ''

def connect():
    wlan = network.WLAN(network.STA_IF)
    wlan.active(True)
    wlan.connect(ssid, password)
    wlan.config(pm=0xa11140)  # 禁止 Pico 低功耗模式
    print(wlan.status())
    
    while not wlan.isconnected():
        print('Waiting for connection...', wlan.status())
        sleep(3)
    ip = wlan.ifconfig()[0]
    print(f'Connected on {ip}')
    return ip

def open_socket(ip):
    address = (ip, 8081)
    connection = socket.socket()
    connection.bind(address)
    connection.listen(1)
    print("listening...")
    return connection

def urldecode(encoded_str):
    """
    简易URL解码，只处理 + 和 %xx (ASCII 范围)。
    如果需要支持更多字符集，可自行扩展。
    """
    import binascii
    result = ''
    i = 0
    while i < len(encoded_str):
        c = encoded_str[i]
        if c == '+':
            result += ' '
            i += 1
        elif c == '%' and i + 2 < len(encoded_str):
            hex_val = encoded_str[i+1:i+3]
            # 尝试解码为ASCII字符
            try:
                result += binascii.unhexlify(hex_val).decode('utf-8')
            except:
                # 如果出错，就原样拼接
                result += f"%{hex_val}"
            i += 3
        else:
            result += c
            i += 1
    return result

def webpage(temperature, state):
    """
    生成网页：
      1. 一个文本框 + Send按钮，提交到 /lighton?msg=xxx
      2. 一个 Clear 按钮，提交到 /lightoff
    """
    html = f"""
    <!DOCTYPE html>
    <html>
    <head><meta charset="UTF-8"></head>
    <body>
      <form action="/lighton">
        <input type="text" name="msg" placeholder="Enter text"/>
        <input type="submit" value="Send" />
      </form>
      <form action="/lightoff">
        <input type="submit" value="Clear" />
      </form>
    </body>
    </html>
    """
    return str(html)

def serve(connection):
    state = 'OFF'
    pico_led.off()
    
    while True:
        client_socket, addr = connection.accept()
        request = client_socket.recv(1024)
        request_str = str(request)
        print(request_str)
        
        # 解析请求路径 (例如 "/lighton?msg=Hello%20World")
        try:
            path = request_str.split()[1]
        except IndexError:
            path = '/'
        
        # 如果是 /lighton?xxx
        if path.startswith('/lighton?'):
            # 先把 LED 打开
            state = 'ON'
            pico_led.on()
            
            # 提取 "msg=" 后的内容
            query_str = path[len('/lighton?'):]  # msg=Hello%20World
            message = ""
            if "msg=" in query_str:
                # 拆分出 msg 的值
                msg_part = query_str.split("msg=")[1]  # 例如 "Hello%20World"
                # 进行 URL 解码
                message = urldecode(msg_part)
            
            # 在LCD上显示该文字
            d.clear()
            d.setCursor(0, 0)
            d.print(message[:16])  # 最多显示16字符，如果要换行可自行处理
            
        elif path.startswith('/lightoff'):
            # 关闭 LED 并清屏
            state = 'OFF'
            pico_led.off()
            d.clear()
        
        # 读取温度
        temperature = pico_temp_sensor.temp
        html = webpage(temperature, state)

        # 返回 HTTP 响应
        file_header = "HTTP/1.1 200 OK\r\nContent-Type: text/html\r\n\r\n"
        client_socket.sendall(file_header + html)
        client_socket.close()

try:
    ip = connect()
    connection = open_socket(ip)
    serve(connection)
except KeyboardInterrupt:
    machine.reset()
