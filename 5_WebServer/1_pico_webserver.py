import network
import socket
import binascii
from time import sleep
from picozero import pico_temp_sensor, pico_led
import machine

# ssid = 'hiwifi'
# password = 'hiwifi123'
ssid = 'hihi'
password = ''

def connect():
    #Connect to WLAN
    wlan = network.WLAN(network.STA_IF)
    wlan.active(True)
    wlan.connect(ssid, password)
    wlan.config(pm=0xa11140) # new change: 禁止pico低功耗模式
    print(wlan.status())
    
    while wlan.isconnected() == False:
        print('Waiting for connection...', wlan.status())
        sleep(3)
    ip = wlan.ifconfig()[0]
    print(f'Connected on {ip}')
    return ip

def open_socket(ip):
    # Open a socket

    # address
    address = (ip, 8081)
    # address = ('0.0.0.0', 80) # CHANGE
    # address = (ip, 5900)

    connection = socket.socket()
    connection.bind(address)
    connection.listen(1)
    print("listening...")
    return connection

def webpage(temperature, state):
    #Template HTML
    html = f"""
            <!DOCTYPE html>
            <html>
            <form action="./lighton">
            <input type="submit" value="Light on" />
            </form>
            <form action="./lightoff">
            <input type="submit" value="Light off" />
            </form>
            <p>LED is {state}</p>
            <p>Temperature is {temperature}</p>
            </body>
            </html>
            """
    return str(html)

def serve(connection):
    #Start a web server
    state = 'OFF'
    pico_led.off()
    temperature = 0
    while True:
        client = connection.accept()[0]
        request = client.recv(1024)
        request = str(request)
        print(request)
        try:
            request = request.split()[1]
        except IndexError:
            pass
        if request == '/lighton?':
            state = 'ON'
            pico_led.on()
        elif request =='/lightoff?':
            pico_led.off()
            state = 'OFF'
        temperature = pico_temp_sensor.temp
        html = webpage(temperature, state)

        file_header = "HTTP/1.1 200 OK\r\nContent-Type: text/html\r\n\r\n"
        client.sendall(file_header + html)  # 发送HTTP头部 + HTML网页内容
        client.close()
        
try:
    ip = connect()
    connection = open_socket(ip)
    serve(connection)
except KeyboardInterrupt:
    machine.reset()