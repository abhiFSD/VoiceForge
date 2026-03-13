"""
LLM Service — Google Gemini Flash (gemini-2.0-flash).

Features:
- Conversational chat with memory-aware history injection
- Function calling: get_current_time, calculate, get_weather
- Token usage tracking
- Graceful error handling with fallback responses
"""

from __future__ import annotations

import asyncio
import json
import math
import time
from datetime import datetime, timezone
from typing import Any
from zoneinfo import ZoneInfo, ZoneInfoNotFoundError

import google.generativeai as genai
from google.generativeai import GenerationConfig
from google.generativeai.types import HarmBlockThreshold, HarmCategory

from models.schemas import ToolCallResult, TokenUsage
from utils.logger import get_logger

log = get_logger(__name__)

# ---------------------------------------------------------------------------
# System prompt
# ---------------------------------------------------------------------------

SYSTEM_PROMPT = (
    "You are a helpful voice assistant. Keep responses concise and conversational — "
    "under 3 sentences. You're being spoken to, so be natural. Avoid markdown, bullet "
    "points, or formatting — speak in plain conversational prose. If you don't know "
    "something, say so directly."
)

# ---------------------------------------------------------------------------
# Tool definitions (Gemini function declarations)
# ---------------------------------------------------------------------------

TOOLS_SCHEMA = [
    {
        "function_declarations": [
            {
                "name": "get_current_time",
                "description": "Get the current date and time, optionally in a specific timezone.",
                "parameters": {
                    "type": "object",
                    "properties": {
                        "timezone": {
                            "type": "string",
                            "description": (
                                "IANA timezone name, e.g. 'America/New_York', 'Asia/Kolkata', "
                                "'UTC'. Defaults to UTC if not provided."
                            ),
                        }
                    },
                    "required": [],
                },
            },
            {
                "name": "calculate",
                "description": (
                    "Evaluate a mathematical expression and return the result. "
                    "Supports basic arithmetic (+, -, *, /), exponentiation (**), "
                    "and standard math functions (sin, cos, sqrt, log, etc.)."
                ),
                "parameters": {
                    "type": "object",
                    "properties": {
                        "expression": {
                            "type": "string",
                            "description": "The math expression to evaluate, e.g. '2 ** 10 + sqrt(144)'",
                        }
                    },
                    "required": ["expression"],
                },
            },
            {
                "name": "get_weather",
                "description": "Get current weather conditions for a city.",
                "parameters": {
                    "type": "object",
                    "properties": {
                        "city": {
                            "type": "string",
                            "description": "City name, e.g. 'New York', 'London', 'Mumbai'",
                        }
                    },
                    "required": ["city"],
                },
            },
        ]
    }
]

# ---------------------------------------------------------------------------
# LLMResponse dataclass
# ---------------------------------------------------------------------------


class LLMResponse:
    __slots__ = ("text", "tool_calls", "token_usage", "latency_ms", "error")

    def __init__(
        self,
        text: str,
        tool_calls: list[ToolCallResult],
        token_usage: TokenUsage | None,
        latency_ms: float,
        error: str | None = None,
    ) -> None:
        self.text = text
        self.tool_calls = tool_calls
        self.token_usage = token_usage
        self.latency_ms = latency_ms
        self.error = error


# ---------------------------------------------------------------------------
# LLM Service
# ---------------------------------------------------------------------------


class LLMService:
    """
    Gemini Flash service with function calling and conversation history.

    Async-safe: all Gemini SDK calls are run in a thread pool since the
    google-generativeai SDK is synchronous.
    """

    def __init__(
        self,
        api_key: str,
        model_name: str = "gemini-2.0-flash",
        max_output_tokens: int = 1024,
        temperature: float = 0.7,
    ) -> None:
        self._api_key = api_key
        self._model_name = model_name
        self._max_output_tokens = max_output_tokens
        self._temperature = temperature
        self._model: genai.GenerativeModel | None = None
        self._initialized = False
        self._init_error: str | None = None

        log.info("LLMService initialized (model={})", model_name)

    # ------------------------------------------------------------------
    # Lifecycle
    # ------------------------------------------------------------------

    def initialize(self) -> None:
        """Configure the Gemini SDK and create the model object."""
        if self._initialized:
            return

        try:
            if not self._api_key:
                raise ValueError("GEMINI_API_KEY is not set")

            genai.configure(api_key=self._api_key)

            safety_settings = {
                HarmCategory.HARM_CATEGORY_HARASSMENT: HarmBlockThreshold.BLOCK_ONLY_HIGH,
                HarmCategory.HARM_CATEGORY_HATE_SPEECH: HarmBlockThreshold.BLOCK_ONLY_HIGH,
                HarmCategory.HARM_CATEGORY_SEXUALLY_EXPLICIT: HarmBlockThreshold.BLOCK_ONLY_HIGH,
                HarmCategory.HARM_CATEGORY_DANGEROUS_CONTENT: HarmBlockThreshold.BLOCK_ONLY_HIGH,
            }

            generation_config = GenerationConfig(
                temperature=self._temperature,
                max_output_tokens=self._max_output_tokens,
                candidate_count=1,
            )

            self._model = genai.GenerativeModel(
                model_name=self._model_name,
                system_instruction=SYSTEM_PROMPT,
                tools=TOOLS_SCHEMA,
                safety_settings=safety_settings,
                generation_config=generation_config,
            )
            self._initialized = True
            log.info("Gemini model '{}' ready", self._model_name)

        except Exception as exc:
            self._init_error = str(exc)
            log.error("Failed to initialize Gemini: {}", exc)
            raise

    @property
    def is_ready(self) -> bool:
        return self._initialized and self._model is not None

    # ------------------------------------------------------------------
    # Inference
    # ------------------------------------------------------------------

    async def chat(
        self,
        user_message: str,
        history: list[dict[str, Any]] | None = None,
    ) -> LLMResponse:
        """
        Send a user message to Gemini and get a response.

        Handles function calling in a loop until the model returns
        a final text response.

        Args:
            user_message: The user's transcribed speech text.
            history: Gemini-formatted conversation history from MemoryService.

        Returns:
            LLMResponse with the assistant's text, any tool calls, and usage stats.
        """
        if not self._initialized:
            self.initialize()

        t0 = time.perf_counter()
        tool_calls_made: list[ToolCallResult] = []

        try:
            result = await asyncio.get_event_loop().run_in_executor(
                None,
                lambda: self._chat_sync(user_message, history or [], tool_calls_made),
            )
        except Exception as exc:
            latency_ms = (time.perf_counter() - t0) * 1000
            log.error("Gemini chat error: {}", exc)
            return LLMResponse(
                text="I'm sorry, I encountered an error processing your request. Please try again.",
                tool_calls=[],
                token_usage=None,
                latency_ms=latency_ms,
                error=str(exc),
            )

        latency_ms = (time.perf_counter() - t0) * 1000
        log.info(
            "LLM response: '{}...' ({:.0f}ms, {} tool calls)",
            result["text"][:50],
            latency_ms,
            len(tool_calls_made),
        )

        return LLMResponse(
            text=result["text"],
            tool_calls=tool_calls_made,
            token_usage=result.get("usage"),
            latency_ms=latency_ms,
        )

    def _chat_sync(
        self,
        user_message: str,
        history: list[dict[str, Any]],
        tool_calls_out: list[ToolCallResult],
    ) -> dict[str, Any]:
        """
        Blocking Gemini call with function-calling loop.

        Runs in thread pool executor to avoid blocking the event loop.
        """
        assert self._model is not None

        # Start a chat session with injected history
        chat = self._model.start_chat(history=history)
        response = chat.send_message(user_message)

        final_text = ""
        usage: TokenUsage | None = None

        # Function calling loop — Gemini may request multiple tool calls
        max_iterations = 5
        iterations = 0

        while iterations < max_iterations:
            iterations += 1

            # Extract usage metadata
            if hasattr(response, "usage_metadata") and response.usage_metadata:
                meta = response.usage_metadata
                usage = TokenUsage(
                    prompt_tokens=getattr(meta, "prompt_token_count", 0) or 0,
                    completion_tokens=getattr(meta, "candidates_token_count", 0) or 0,
                    total_tokens=getattr(meta, "total_token_count", 0) or 0,
                )

            # Check if this is a function call response
            candidate = response.candidates[0] if response.candidates else None
            if candidate is None:
                break

            # Check for function calls in the response parts
            function_calls = [
                part.function_call
                for part in candidate.content.parts
                if hasattr(part, "function_call") and part.function_call
            ]

            if not function_calls:
                # Final text response
                try:
                    final_text = response.text.strip()
                except Exception:
                    # Fallback: extract text from parts
                    parts = candidate.content.parts
                    final_text = " ".join(
                        p.text for p in parts if hasattr(p, "text") and p.text
                    ).strip()
                break

            # Execute each function call
            tool_responses = []
            for fc in function_calls:
                tc_result = self._execute_tool(fc.name, dict(fc.args))
                tool_calls_out.append(tc_result)

                tool_responses.append(
                    genai.protos.Part(
                        function_response=genai.protos.FunctionResponse(
                            name=fc.name,
                            response={"result": tc_result.result or tc_result.error},
                        )
                    )
                )

            # Send tool results back to the model
            response = chat.send_message(tool_responses)

        if not final_text:
            final_text = "I'm not sure how to respond to that."

        return {"text": final_text, "usage": usage}

    # ------------------------------------------------------------------
    # Tool implementations
    # ------------------------------------------------------------------

    def _execute_tool(self, name: str, args: dict[str, Any]) -> ToolCallResult:
        """Dispatch and execute a function call from Gemini."""
        log.info("Executing tool: {}({})", name, args)

        handlers = {
            "get_current_time": self._tool_get_current_time,
            "calculate": self._tool_calculate,
            "get_weather": self._tool_get_weather,
        }

        handler = handlers.get(name)
        if handler is None:
            return ToolCallResult(
                tool_name=name,
                arguments=args,
                result=None,
                error=f"Unknown tool: {name}",
            )

        try:
            result = handler(**args)
            return ToolCallResult(
                tool_name=name,
                arguments=args,
                result=result,
                error=None,
            )
        except Exception as exc:
            log.warning("Tool '{}' failed: {}", name, exc)
            return ToolCallResult(
                tool_name=name,
                arguments=args,
                result=None,
                error=str(exc),
            )

    @staticmethod
    def _tool_get_current_time(timezone: str = "UTC") -> str:
        """Return current time in the requested timezone."""
        try:
            tz = ZoneInfo(timezone) if timezone else ZoneInfo("UTC")
        except (ZoneInfoNotFoundError, KeyError):
            tz = ZoneInfo("UTC")
            timezone = "UTC"

        now = datetime.now(tz)
        return (
            f"The current time in {timezone} is "
            f"{now.strftime('%A, %B %d, %Y at %I:%M %p %Z')}."
        )

    @staticmethod
    def _tool_calculate(expression: str) -> str:
        """Safely evaluate a mathematical expression."""
        # Allowlist of safe names for eval
        safe_globals: dict[str, Any] = {
            "__builtins__": {},
            "abs": abs,
            "round": round,
            "min": min,
            "max": max,
            "sum": sum,
            "pow": pow,
            "sqrt": math.sqrt,
            "sin": math.sin,
            "cos": math.cos,
            "tan": math.tan,
            "log": math.log,
            "log2": math.log2,
            "log10": math.log10,
            "exp": math.exp,
            "pi": math.pi,
            "e": math.e,
            "ceil": math.ceil,
            "floor": math.floor,
            "factorial": math.factorial,
        }

        # Basic sanitization
        forbidden = ["import", "exec", "eval", "open", "os", "__"]
        for token in forbidden:
            if token in expression:
                raise ValueError(f"Expression contains forbidden token: {token}")

        result = eval(expression, safe_globals, {})  # noqa: S307
        return f"The result of {expression} is {result}."

    @staticmethod
    def _tool_get_weather(city: str) -> str:
        """Return mock weather data for a city (portfolio demo)."""
        import hashlib

        # Deterministic mock data based on city name
        seed = int(hashlib.md5(city.lower().encode()).hexdigest()[:8], 16)
        conditions = [
            "sunny", "partly cloudy", "cloudy", "light rain",
            "heavy rain", "thunderstorm", "clear", "overcast", "foggy",
        ]
        condition = conditions[seed % len(conditions)]
        temp_c = 10 + (seed % 30)
        humidity = 40 + (seed % 50)
        wind_kmh = 5 + (seed % 40)

        return (
            f"Current weather in {city}: {condition}, "
            f"{temp_c}°C ({int(temp_c * 9 / 5 + 32)}°F), "
            f"humidity {humidity}%, "
            f"wind {wind_kmh} km/h."
        )

    async def get_status(self) -> dict[str, Any]:
        return {
            "initialized": self._initialized,
            "model": self._model_name,
            "error": self._init_error,
        }
