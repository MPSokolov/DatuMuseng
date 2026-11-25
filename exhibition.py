# scene class parent
    # sequence of events and/or waiting for them - play audio/video, do interaction
from abc import ABC, abstractmethod

from router import PiRouter, DeviceRouter, Device, Speaker, Monitor, Command


class Scene(ABC):

    @abstractmethod
    def run(self): ...


class Scene1(Scene):

    def run(self):
        # 1. audio and video plays on main speaker and main screen
        audio_proc = PiRouter.play_audio(
            Speaker.M, "/home/pi/media/scene1.mp3", wait=False
        )
        PiRouter.play_video(Monitor.M, "/home/pi/media/scene1.mp4", wait=True)
        audio_proc.wait()  # Ensure audio has also finished

        # 2. Light on for pedestal 1 after audio/video ends
        DeviceRouter.send_command(Device.KESO_KESO, Command.LIGHT_ON)

        # 3. Wait for pickup keso keso (sensor), then light off
        DeviceRouter.wait_for_event(Device.KESO_KESO, Command.PICKED_UP)
        DeviceRouter.send_command(Device.KESO_KESO, Command.LIGHT_OFF)

        # 4. Wait for visitor to speak into keso keso microphone (sensor), then light on
        DeviceRouter.wait_for_event(Device.KESO_KESO, Command.MIC_TRIGGERED)
        DeviceRouter.send_command(Device.KESO_KESO, Command.LIGHT_ON)

        # 5. Wait for visitor to put keso keso back (sensor), then light off
        DeviceRouter.wait_for_event(Device.KESO_KESO, Command.PUT_DOWN)
        DeviceRouter.send_command(Device.KESO_KESO, Command.LIGHT_OFF)


class Scene2(Scene):

    def run(self):
        # 1. audio and video plays on main speaker and main screen
        # audio_proc = PiRouter.play_audio(
        #     Speaker.M, "/home/pi/media/scene1.mp3", wait=False
        # )
        # PiRouter.play_video(Monitor.M, "/home/pi/media/scene1.mp4", wait=True)
        # audio_proc.wait()  # Ensure audio has also finished

        # 2. Light on for pedestal 1 after audio/video ends
        DeviceRouter.send_command(Device.BOAT_SRC, Command.LIGHT_ON)

        # 3. Wait for pickup boat (sensor), then light off
        DeviceRouter.wait_for_event(Device.BOAT_SRC, Command.PICKED_UP)
        DeviceRouter.send_command(Device.BOAT_SRC, Command.LIGHT_OFF)

        # 4. Turn on light, wait for visitor to put down boat (sensor), then light off
        DeviceRouter.send_command(Device.BOAT_DST, Command.LIGHT_ON)
        DeviceRouter.wait_for_event(Device.BOAT_DST, Command.PUT_DOWN)
        DeviceRouter.send_command(Device.BOAT_DST, Command.LIGHT_OFF)


# state machine - needs to synchronize scene 4

# controller - creating the scenes and running them (main method)
if __name__ == "__main__":
  DeviceRouter.start(broker_host="192.168.137.1")
  try:
    scene2 = Scene2()
    scene2.run()
  finally:
    DeviceRouter.stop()