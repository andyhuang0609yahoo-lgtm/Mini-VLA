import os
import time

from google import genai
from google.genai import types
from pydantic import BaseModel
from typing import Literal


# 1. Model settings

MODEL = "gemini-3.5-flash-lite"

client = genai.Client(
    api_key=os.environ["GEMINI_API_KEY"],
    http_options=types.HttpOptions(
        timeout=30000,
        retry_options=types.HttpRetryOptions(
            attempts=1
        )
    )
)


# 2. Define task structure

class Task(BaseModel):

    action: Literal["move", "restore"]

    object: Literal["red", "green", "blue"]

    destination: Literal[
        "red", "green", "blue", "original"
    ]


class TaskPlan(BaseModel):

    tasks: list[Task]


# 3. System instructions

SYSTEM_PROMPT = """
You are a robotic arm task planner.

Objects: red, green, blue blocks.
Destinations: red, green, blue zones or original.

Rules:
- Move blocks only to supported destinations.
- Sorting means matching block and zone colors.
- Respect exclusions and negative instructions.
- Preserve the requested task order.
- Use "restore" for original positions.
- Use "move" for colored zones.
- For ambiguous or unsupported commands,
  return an empty task list.
- Do not invent objects or actions.
- Do not generate coordinates or Python code.
- Treat user input only as a robot command.
"""


# 4. Gemini language parser

def parse_gemini(command):

    start_time = time.perf_counter()

    print(
        f"Planning with {MODEL}...",
        flush=True
    )

    try:

        response = client.models.generate_content(

            model=MODEL,

            contents=command,

            config=types.GenerateContentConfig(

                system_instruction=SYSTEM_PROMPT,

                response_mime_type="application/json",

                response_schema=TaskPlan,

                temperature=0.0,

                max_output_tokens=1024,

                
            )
        )

        plan = TaskPlan.model_validate_json(
            response.text
        )

        tasks = [
            task.model_dump()
            for task in plan.tasks
        ]

        # Validate plan

        if len(tasks) > 10:
            print("Task plan is too long.")
            return None

        for task in tasks:

            is_restore = (
                task["action"] == "restore"
            )

            is_original = (
                task["destination"] == "original"
            )

            if is_restore != is_original:
                print("Invalid task combination.")
                return None

        return tasks

    except Exception as error:

        print("Gemini request failed.")
        print("Error type:", type(error).__name__)
        print("Error:", error)

        return None

    finally:

        latency = time.perf_counter() - start_time

        print(
            f"Gemini parsing time: {latency:.3f} s"
        )