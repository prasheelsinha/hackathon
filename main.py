import asyncio
import logging
import os
import signal
import traceback

from qwen_vl_utils import smart_resize
from agent import ComputerAgent
from computer import Computer
from dotenv import load_dotenv

# Set up logging to see what the agent is doing
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)
def handle_sigint(sig, frame):
    """Handle Ctrl+C gracefully"""
    print("\n\nExecution interrupted by user. Exiting gracefully...")
    exit(0)
async def fill_application():
    # Configure Ollama as the model provider
    os.environ["LITELLM_FORCE_JSON_TOOL_CALLS"] = "True"
    os.environ["OPENAI_API_BASE"] = "http://localhost:11434/v1"
    os.environ["OPENAI_API_KEY"] = "ollama_chat"
    
    # Create the Docker computer environment
    computer = Computer(
        os_type="linux",
        provider_type="docker",
        image="trycua/cua-xfce:latest",
        name="cua",
        memory="8GB",
        cpu="4",
        display="1024x768"
    )
    
    print("Starting Linux Sandbox...")
    await computer.run()
    
    try:
        # Create the AI agent
        agent = ComputerAgent(
            model="openai/qwen2.5vl:3b",
            tools=[computer],
            only_n_most_recent_images=3,
            verbosity=logging.INFO,
            trajectory_dir="trajectories",
            use_prompt_caching=True,
            max_trajectory_budget=5.0,
        )
        
        tasks = [
            "Open a text editor",
            "Write a haiku about AI agents",
            "Save the file as haiku.txt"
        ]
        history = []
        
        for i, task in enumerate(tasks, 1):
            print(f"\n[Task {i}/{len(tasks)}] {task}")
            history.append({"role": "user", "content": task})
            async for result in agent.run(history, stream=False):
                history += result.get("output", [])
                for item in result.get("output", []):
                    if item.get("type") == "message":
                        content = item.get("content", [])
                        for content_part in content:
                            if content_part.get("text"):
                                logger.info(f"Agent: {content_part.get('text')}")
                    elif item.get("type") == "computer_call":
                        action = item.get("action", {})
                        action_type = action.get("type", "")
                        logger.debug(f"Computer Action: {action_type}")
            print(f"✅ Task {i}/{len(tasks)} completed")
        print("\n🎉 All tasks completed successfully!")
    except Exception as e:
        logger.error(f"Error in fill_application: {e}")
        traceback.print_exc()
        raise
    finally:
        await computer.disconnect()
def main():
    try:
        load_dotenv()
        signal.signal(signal.SIGINT, handle_sigint)
        asyncio.run(fill_application())
    except Exception as e:
        logger.error(f"Error running automation: {e}")
        traceback.print_exc()
if __name__ == "__main__":
    main()