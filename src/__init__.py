"""
src package: the agent side of the workflow.

KNIME computes (three workflows, started by knime_runner), the Jev model
decides (jev_client), crewAI agents examine, steer KNIME and explain
(agents, strategy), actions act, and the pipeline module wires it together.
"""
