from google.adk.agents import Agent
from google.adk.live import CascadeLive

from gnani_adk import Gnani, GnaniSTT, GnaniTTS

root_agent = Agent(
    name="voice_assistant",
    model=CascadeLive(model=Gnani(), stt=GnaniSTT(), tts=GnaniTTS()),
    instruction="Answer briefly in the user's language.",
)
