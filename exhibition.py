from router import DeviceRouter
from scenes import *


def run_exhibit():
  # 1. Sequential opening scenes
  # Scene1.run()
  Scene2.run()

  # 2. Scene 3 -> Scene 4 letter pickup (each side unlocks independently, waits until BOTH letters are held)
  # Scene3.play_intro()
  ParallelScene.chain(Scene3, Scene4)

  # 3. Scene 4 synchronized mic reading (L -> R ping-pong)
  Scene4.run_dialogue(exchanges=1)  # Change exchanges=2 or 3 if they go back and forth multiple times

  # 4. Scene 5 (all three sides required)
  Scene5.run()

  # 5. Closing scenes
  Scene6.run()
  Scene7.run()

if __name__ == "__main__":
  DeviceRouter.start(broker_host="192.168.137.1")
  try:
    run_exhibit()
  finally:
    DeviceRouter.stop()
