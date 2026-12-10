from google.adk.agents import Agent

from gnani_adk import Gnani

root_agent = Agent(name="assistant", model=Gnani(), instruction="Answer briefly.")
