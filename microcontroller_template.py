import os
import time
import board
import random
import neopixel
import digitalio
import busio
import adafruit_connection_manager
from adafruit_esp32spi import adafruit_esp32spi
import adafruit_minimqtt.adafruit_minimqtt as MQTT

# =====================================================================
#  YOUR CODE HERE — Edit everything inside this section
# =====================================================================

DEVICE = "boat_src"      # Change this to what you used on the Raspberry Pi
TOUCH_EVENT = "picked_up"   # Change this to what you used on the Raspberry Pi

# # EXAMPLE
#
# # --- Hardware setup ---
# NUM_LEDS = 3
# pixels = neopixel.NeoPixel(
#     board.D13,
#     NUM_LEDS,
#     brightness=1.0,
#     auto_write=False,
#     pixel_order=neopixel.GRBW
# )
# pixels.fill((0, 0, 0, 0))
# pixels.show()
#
# touch = digitalio.DigitalInOut(board.D7)
# touch.direction = digitalio.Direction.INPUT
# touch.pull = digitalio.Pull.DOWN
#
# # --- Device variables ---
# PULSE_SPEED = 0.05
# PULSE_AMOUNT = 0.1
# LED_COLOR = (0, 0, 255, 0)
# DEBOUNCE_TIME = 0.3
#
# brightness = 0.0
# fade_direction = 1
# last_update = time.monotonic()
# light_enabled = False
# event_sent = False
# last_touch = touch.value
# last_touch_time = -1.0

# --- Runs whenever an MQTT command arrives ---
def on_command(message):   # EDIT ONLY THE CONTENTS OF THIS FUNCTION
    global light_enabled, brightness, fade_direction, event_sent    # If you want to change a device variable put it here

    # # EXAMPLE
    # if message == "light_on":
    #     light_enabled = True
    #     event_sent = False
    #     brightness = 0.0
    #     fade_direction = 1
    # elif message == "light_off":
    #     light_enabled = False
    #     pixels.fill((0, 0, 0, 0))
    #     pixels.show()

# --- Runs continuously inside the main loop (call send_event("name") to publish) ---
def on_loop(now):   # EDIT ONLY THE CONTENTS OF THIS FUNCTION
    global last_touch, last_touch_time, event_sent, last_update, brightness, fade_direction    # If you want to change a device variable put it here

    # EXAMPLE
    # # Touch sensor detection
    # current_touch = touch.value
    # if current_touch and not last_touch:
    #     if now - last_touch_time > DEBOUNCE_TIME:
    #         last_touch_time = now
    #         if light_enabled and not event_sent:
    #             send_event(TOUCH_EVENT)
    #             event_sent = True
    # last_touch = current_touch
    #
    # # Pulse animation
    # if light_enabled and (now - last_update >= PULSE_SPEED):
    #     last_update = now
    #     brightness += PULSE_AMOUNT * fade_direction
    #
    #     if brightness >= 1.0:
    #         brightness = 1.0
    #         fade_direction = -1
    #     elif brightness <= 0.0:
    #         brightness = 0.0
    #         fade_direction = 1
    #
    #     color = tuple(int(channel * brightness) for channel in LED_COLOR)
    #     pixels.fill(color)
    #     pixels.show()

# =====================================================================
#  DO NOT EDIT BELOW THIS LINE — WiFi, MQTT, Status LED & Main Loop
# =====================================================================

COMMAND_TOPIC = f"exhibit/{DEVICE}/command"
EVENT_TOPIC = f"exhibit/{DEVICE}/event"
STATUS_LED_BRIGHTNESS = 0.05

# --- Onboard status LED setup ---
dotstar_clk = digitalio.DigitalInOut(board.APA102_SCK)
dotstar_clk.direction = digitalio.Direction.OUTPUT
dotstar_data = digitalio.DigitalInOut(board.APA102_MOSI)
dotstar_data.direction = digitalio.Direction.OUTPUT

def _dotstar_write_byte(val):
    for bit in range(7, -1, -1):
        dotstar_data.value = bool((val >> bit) & 1)
        dotstar_clk.value = True
        dotstar_clk.value = False

def set_status_led(r, g, b, brightness=STATUS_LED_BRIGHTNESS):
    bright_byte = 0xE0 | max(1, int(brightness * 31)) if (r or g or b) else 0xE0
    scale = min(1.0, brightness / 0.05)
    r_dim, g_dim, b_dim = int(r * scale), int(g * scale), int(b * scale)
    for byte in (0, 0, 0, 0, bright_byte, b_dim, g_dim, r_dim, 255, 255, 255, 255):
        _dotstar_write_byte(byte)

def flash_red_connecting(duration=1.0):
    end_time = time.monotonic() + duration
    while time.monotonic() < end_time:
        set_status_led(255, 0, 0)
        time.sleep(0.15)
        set_status_led(0, 0, 0)
        time.sleep(0.15)

set_status_led(255, 0, 0)

# --- WiFi setup ---
def connect_wifi():
    while not esp.is_connected:
        set_status_led(255, 0, 0)
        try:
            esp.connect_AP(os.getenv("WIFI_SSID"), os.getenv("WIFI_PASSWORD"))
        except (RuntimeError, ConnectionError) as e:
            print("WiFi connection failed, resetting ESP32:", e)
            esp.reset()
            flash_red_connecting(2.0)
    set_status_led(0, 255, 0)

esp32_cs = digitalio.DigitalInOut(board.D9)
esp32_ready = digitalio.DigitalInOut(board.D11)
esp32_reset = digitalio.DigitalInOut(board.D12)
spi = busio.SPI(board.SCK, board.MOSI, board.MISO)
esp = adafruit_esp32spi.ESP_SPIcontrol(spi, esp32_cs, esp32_ready, esp32_reset)

esp.reset()
flash_red_connecting(1.0)
print("ESP32 firmware:", esp.firmware_version)
print("Connecting to WiFi...")
connect_wifi()
print("Connected to WiFi | IP:", esp.pretty_ip(esp.ip_address))

pool = adafruit_connection_manager.get_radio_socketpool(esp)
time.sleep(1)

# --- MQTT setup ---
unique_client_id = f"{DEVICE}_{random.randint(1000, 9999)}"
mqtt_client = MQTT.MQTT(
    broker=os.getenv("MQTT_BROKER"),
    port=int(os.getenv("MQTT_PORT", 1883)),
    client_id=unique_client_id,
    socket_pool=pool,
    socket_timeout=0.1,
    is_ssl=False
)

def send_event(event_name):
    mqtt_client.publish(EVENT_TOPIC, event_name)
    print("[EVENT]", event_name)

def _on_connect(client, userdata, flags, rc):
    print("Connected to MQTT broker as", unique_client_id)
    client.subscribe(COMMAND_TOPIC)
    print("Subscribed to:", COMMAND_TOPIC)

def _on_message(client, topic, message):
    print("[COMMAND]", topic, message)
    if topic == COMMAND_TOPIC:
        on_command(message)

mqtt_client.on_connect = _on_connect
mqtt_client.on_message = _on_message

while True:
    try:
        print("Connecting to MQTT broker...")
        mqtt_client.connect()
        break
    except Exception as e:
        print("MQTT connect failed, retrying in 2s:", e)
        time.sleep(2)

# --- Main loop ---
while True:
    if not esp.is_connected:
        print("WiFi disconnected! Reconnecting...")
        connect_wifi()

    try:
        mqtt_client.loop(timeout=0.1)
    except Exception as e:
        print("MQTT loop error, reconnecting:", e)
        try:
            mqtt_client.reconnect()
        except Exception:
            time.sleep(1)
        continue

    on_loop(time.monotonic())
    time.sleep(0.005)
