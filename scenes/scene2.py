from router import PiRouter, Speaker, Device, Monitor, DeviceRouter, Command
from .base import Scene

class Scene2(Scene):

  @staticmethod
  def run():
    # 1. Audio and video plays on main speaker and main screen
    audio_proc = PiRouter.play_audio(
        Speaker.M, "C:\\Users\\stepan\\Downloads\\Scene1.mp4", wait=False
    )
    PiRouter.play_video(Monitor.M, "C:\\Users\\stepan\\Downloads\\Scene1.mp4", wait=True)
    audio_proc.wait()

    # 2. Light on for boat source pedestal
    DeviceRouter.send_command(Device.BOAT_SRC, Command.LIGHT_ON)

    # 3. Wait for pickup boat, then light off
    DeviceRouter.wait_for_event(Device.BOAT_SRC, Command.PICKED_UP)
    DeviceRouter.send_command(Device.BOAT_SRC, Command.LIGHT_OFF)

    # 4. Turn on destination light, wait for put down, then light off
    DeviceRouter.send_command(Device.BOAT_DST, Command.LIGHT_ON)
    DeviceRouter.wait_for_event(Device.BOAT_DST, Command.PUT_DOWN)
    DeviceRouter.send_command(Device.BOAT_DST, Command.LIGHT_OFF)