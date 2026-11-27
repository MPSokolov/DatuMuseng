from router import DeviceRouter, Device, Command
from .base import Scene


class Scene1(Scene):

  @staticmethod
  def run():
    # 1. Audio and video plays on main speaker and main screen
    # audio_proc = PiRouter.play_audio(
    #     Speaker.M, "/home/pi/media/scene1.mp3", wait=False
    # )
    # PiRouter.play_video(Monitor.M, "/home/pi/media/scene1.mp4", wait=True)
    # audio_proc.wait()

    # 2. Light on for keso keso after audio/video ends
    DeviceRouter.send_command(Device.KESO_KESO, Command.LIGHT_ON)

    # 3. Wait for pickup, then light off
    DeviceRouter.wait_for_event(Device.KESO_KESO, Command.PICKED_UP)
    DeviceRouter.send_command(Device.KESO_KESO, Command.LIGHT_OFF)

    # 4. Wait for visitor to speak into microphone, then light on
    DeviceRouter.wait_for_event(Device.KESO_KESO, Command.MIC_TRIGGERED)
    DeviceRouter.send_command(Device.KESO_KESO, Command.LIGHT_ON)

    # 5. Wait for visitor to put keso keso back, then light off
    DeviceRouter.wait_for_event(Device.KESO_KESO, Command.PUT_DOWN)
    DeviceRouter.send_command(Device.KESO_KESO, Command.LIGHT_OFF)
