from router import DeviceRouter, Command, Device
from .base import Scene


class Scene7(Scene):

  @staticmethod
  def run():
    # 1. Audio and video plays on main speaker and main screen
    # audio_proc = PiRouter.play_audio(
    #     Speaker.M, "/home/pi/media/scene2.mp3", wait=False
    # )
    # PiRouter.play_video(Monitor.M, "/home/pi/media/scene2.mp4", wait=True)
    # audio_proc.wait()

    # 2. Light on for boat source pedestal
    DeviceRouter.send_command(Device.SCENE_7_SRC, Command.LIGHT_ON)

    # 3. Wait for pickup boat, then light off
    DeviceRouter.wait_for_event(Device.SCENE_7_SRC, Command.PICKED_UP)
    DeviceRouter.send_command(Device.SCENE_7_SRC, Command.LIGHT_OFF)

    # 4. Turn on destination light, wait for put down, then light off
    DeviceRouter.send_command(Device.SCENE_7_DST, Command.LIGHT_ON)
    DeviceRouter.wait_for_event(Device.SCENE_7_DST, Command.PUT_DOWN)
    DeviceRouter.send_command(Device.SCENE_7_DST, Command.LIGHT_OFF)