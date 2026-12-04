from enum import StrEnum, auto
import os
import subprocess
import threading
import paho.mqtt.client as mqtt
import shutil

MPV_BIN = shutil.which("mpv") or r"C:\Program Files\MPV Player\mpv.exe"


class Device(StrEnum):
  # scene 1
  KESO_KESO = auto()

  # scene 2
  BOAT_SRC = auto()
  BOAT_DST = auto()

  # scene 3
  PEDESTAL_3L_SRC = auto()
  PEDESTAL_3L_DST = auto()
  PEDESTAL_3R_SRC = auto()
  PEDESTAL_3R_DST = auto()

  # scene 4
  PEDESTAL_4L_SRC = auto()
  PEDESTAL_4L_DST = auto()
  PEDESTAL_4R_SRC = auto()
  PEDESTAL_4R_DST = auto()

  # scene 5
  PEDESTAL_5L_SRC = auto()
  PEDESTAL_5L_DST = auto()
  PEDESTAL_5M_SRC = auto()
  PEDESTAL_5M_DST = auto()
  PEDESTAL_5R_SRC = auto()
  PEDESTAL_5R_DST = auto()

  # scene 6 & 7
  SCENE_6_SRC = auto()
  SCENE_6_DST = auto()
  SCENE_7_SRC = auto()
  SCENE_7_DST = auto()


class Command(StrEnum):
  LIGHT_ON = auto()
  LIGHT_OFF = auto()

  PICKED_UP = auto()
  PUT_DOWN = auto()

  MIC_TRIGGERED = auto()


class Monitor(StrEnum):
  M = "0"
  L = "1"
  R = "2"


class Speaker(StrEnum):
  L = "alsa/hdmi:CARD=vc4hdmi0,DEV=0"
  M = "auto"
  R = "alsa/hdmi:CARD=vc4hdmi0,DEV=2"


class PiRouter:

  @classmethod
  def _get_env(cls) -> dict:
    env = os.environ.copy()
    env["XDG_RUNTIME_DIR"] = "/run/user/1000"
    env["WAYLAND_DISPLAY"] = "wayland-0"
    return env

  @classmethod
  def play_video(
      cls, monitor: Monitor, video_path: str, wait: bool = False
  ) -> subprocess.Popen:
    command = [
        MPV_BIN,
        "--fs",
        "--no-config",
        "--idle=no",
        f"--screen={monitor.value}",
        "--no-terminal",
        "--no-audio",
        video_path,
    ]
    proc = subprocess.Popen(command, env=cls._get_env())
    if wait:
      proc.wait()
    return proc

  @classmethod
  def play_audio(
      cls,
      speaker: Speaker,
      audio_path: str,
      volume: int = 100,
      wait: bool = False,
  ) -> subprocess.Popen:
    command = [
        MPV_BIN,
        "--no-config",
        "--idle=no",
        "--no-video",
        "--force-window=no",
        "--no-terminal",
        f"--audio-device={speaker.value}",
        f"--volume={volume}",
        audio_path,
    ]
    proc = subprocess.Popen(command, env=cls._get_env())
    if wait:
      proc.wait()
    return proc


class DeviceRouter:
  broker_host: str = "localhost"
  port: int = 1883
  base_topic: str = "exhibit"
  client: mqtt.Client | None = None

  _waiters: dict[tuple[Device, str], threading.Event] = {}
  _lock = threading.Lock()

  @classmethod
  def start(
      cls,
      broker_host: str = "localhost",
      port: int = 1883,
      base_topic: str = "exhibit",
  ):
    cls.broker_host = broker_host
    cls.port = port
    cls.base_topic = base_topic

    cls.client = mqtt.Client(
        mqtt.CallbackAPIVersion.VERSION2, client_id="Pi_Master"
    )
    cls.client.on_connect = cls._on_connect
    cls.client.on_message = cls._on_message

    cls.client.connect(cls.broker_host, cls.port, 60)
    cls.client.loop_start()

  @classmethod
  def stop(cls):
    if cls.client:
      cls.client.loop_stop()
      cls.client.disconnect()

  @classmethod
  def _on_connect(cls, client, userdata, flags, rc, properties=None):
    print(f"Connected to MQTT broker (rc={rc})")
    client.subscribe(f"{cls.base_topic}/+/event")

  @classmethod
  def _on_message(cls, client, userdata, msg):
    parts = msg.topic.split("/")
    payload = msg.payload.decode().strip()

    if len(parts) != 3:
      return

    raw_device = parts[1].lower()
    try:
      device = Device(raw_device)
    except ValueError:
      print(f"Ignored message from unknown device: {raw_device}")
      return

    print(f"[EVENT] {device.name} -> {payload}")

    # Wake up any Scene currently waiting on this (device, payload)
    with cls._lock:
      event = cls._waiters.get((device, payload))
      if event:
        event.set()

  @classmethod
  def wait_for_event(
      cls, device: Device, expected_payload: Command, timeout: float | None = None
  ) -> bool:
    # Pauses the Scene thread until `device` publishes `expected_payload`.
    event = threading.Event()
    key = (device, expected_payload.value)

    with cls._lock:
      cls._waiters[key] = event

    try:
      return event.wait(timeout=timeout)
    finally:
      with cls._lock:
        if cls._waiters.get(key) is event:
          del cls._waiters[key]

  @classmethod
  def send_command(cls, device: Device, command: Command):
    if not cls.client:
      raise RuntimeError("DeviceRouter has not been started.")
    topic = f"{cls.base_topic}/{device.value}/command"
    print(f"[COMMAND] {topic} -> {command.value}")
    cls.client.publish(topic, command.value)
