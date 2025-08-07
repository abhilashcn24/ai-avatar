import os
from dotenv import load_dotenv
from prompts import AGENT_INSTRUCTION, SESSION_INSTRUCTION
from livekit import agents
from livekit.agents import AgentSession, Agent, RoomInputOptions
from livekit.plugins import (
    openai,
    noise_cancellation,
    tavus,
)
from mcp_client import MCPServerSse
from mcp_client.agent_tools import MCPToolsIntegration

load_dotenv()


class Assistant(Agent):
    def __init__(self) -> None:
        super().__init__(instructions=AGENT_INSTRUCTION)

    @property
    def name(self) -> str:
        return "nova-ai"



async def entrypoint(ctx: agents.JobContext):
    mcp_server = MCPServerSse(
        params={"url": os.environ.get("N8N_MCP_SERVER_URL")},
        cache_tools_list=True,
        name="SSE MCP Server"
    )

    agent = await MCPToolsIntegration.create_agent_with_tools(
        agent_class=Assistant, mcp_servers=[mcp_server]
    )

    avatar = tavus.AvatarSession(
        api_key=os.environ.get("TAVUS_API_KEY"),
        persona_id=os.environ.get("PERSONA_ID"),
        replica_id=os.environ.get("REPLICA_ID"),
    )

    session = AgentSession(
        llm=openai.realtime.RealtimeModel(
            voice="coral",

            api_key=os.environ.get("OPENAI_API_KEY"),
        ),
    )

    await avatar.start(agent_session=session, room=ctx.room)

    await session.start(
        room=ctx.room,
        agent=agent,
        room_input_options=RoomInputOptions(
            # LiveKit Cloud enhanced noise cancellation
            # - If self-hosting, omit this parameter
            # - For telephony applications, use `BVCTelephony` for best results
            noise_cancellation=noise_cancellation.BVC(),
        ),
    )

    await session.generate_reply(
        instructions=SESSION_INSTRUCTION,
    )


if __name__ == "__main__":
    agents.cli.run_app(agents.WorkerOptions(entrypoint_fnc=entrypoint))