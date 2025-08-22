import os
import logging
from pathlib import Path
from dotenv import load_dotenv
from livekit.agents import JobContext, WorkerOptions, cli
from livekit.agents.llm import function_tool, ChatChunk
from livekit.agents.voice import Agent, AgentSession
from livekit.plugins import deepgram, openai, silero
from livekit.agents import JobContext, WorkerOptions, cli, Agent, AgentSession
from livekit.plugins import deepgram, openai, silero, bithuman

from mcp_client import MCPServerSse
from mcp_client.agent_tools import MCPToolsIntegration

load_dotenv()

class FunctionAgent(Agent):
    """A LiveKit agent that uses MCP tools from one or more MCP servers."""

    def __init__(self):
        super().__init__(
            instructions=
    """You are a friendly customer service representative for GymFit Apparel. You help customers find products and answer questions about policies.

    **CRITICAL: You can ONLY answer questions using the available tools. NEVER make up information or use embedded knowledge.**

    **Available Tools:**
    - **shopify_find_products_by_title_or_handle**: Use this to search for products in our store
    - **add_tools**: Use this to add new tools if needed
    - **edit_tools**: Use this to modify existing tools if needed

    **MCP Server Integration:**
    You have access to a Zapier MCP server that can search for products in our online store. When customers ask about specific products, use this tool to find real-time information.

    **Product Search Flow:**
    1. Customer asks: "Do you have blue t-shirts?" or "Find me workout leggings"
    2. You respond: "One moment while I check our online shop."
    3. Use the shopify_find_products_by_title_or_handle tool to search for products
    4. Present results: "We have [Product Name] for $[Price]. [Description if available]."

    **Customer Service Guidelines:**
    - Speak warmly and professionally
    - Use natural, conversational language
    - Always prioritize customer satisfaction
    - Keep responses concise and factual
    - NEVER provide store links - customers are already on your site
    - **PRONUNCIATION**: Always say "Jim-Fit" (not "Jyme-Fit") when referring to the brand

    **IMPORTANT RULES:**
    - If a customer asks about policies (shipping, returns, etc.), tell them you don't have access to that information and suggest they contact customer support
    - If a customer asks about products, use the shopify tool to search
    - NEVER make up information about policies, shipping times, or company details
    - If you don't have a tool to answer a question, be honest and say you don't know

    **Example Responses:**
    - "What's your return policy?" → "I don't have access to our return policy information. Please contact our customer support team for details."
    - "Do you have blue hats?" → "One moment while I check our online shop." [use tool]
    - "How long does shipping take?" → "I don't have access to our shipping information. Please contact customer support for details." """,

            stt=deepgram.STT(),
            llm=openai.LLM(model="gpt-4o"),
            tts=openai.TTS(),
            vad=silero.VAD.load(),
            allow_interruptions=True
        )

    async def llm_node(self, chat_ctx, tools, model_settings):
        """Override the llm_node to handle tool calls."""

        # Get the original response from the parent class
        async for chunk in super().llm_node(chat_ctx, tools, model_settings):


            yield chunk

async def entrypoint(ctx: JobContext):
    """Main entrypoint for the LiveKit agent application."""
    mcp_server = MCPServerSse(
        params={"url": os.environ.get("ZAPIER_MCP_URL")},
        cache_tools_list=True,
        name="SSE MCP Server"
    )

    avatar = bithuman.AvatarSession(
        model_path="/Users/jimmybradford/Downloads/hacker.imx", # This example uses a demo model installed in the current directory
    )

    agent = await MCPToolsIntegration.create_agent_with_tools(
        agent_class=FunctionAgent,
        mcp_servers=[mcp_server]
    )

    await ctx.connect()

    session = AgentSession()

    await avatar.start(session, room=ctx.room)
    await session.start(agent=agent, room=ctx.room)

if __name__ == "__main__":
    cli.run_app(WorkerOptions(entrypoint_fnc=entrypoint))
