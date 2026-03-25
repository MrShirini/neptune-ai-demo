import openai
import tiktoken
import logging
from typing import Optional, List, Dict, Any, Tuple
from langchain_core.chat_history import BaseChatMessageHistory
from langchain_core.messages import BaseMessage, AIMessage, HumanMessage, SystemMessage
from langchain_core.pydantic_v1 import BaseModel, Field
from config import *
from phi.assistant import Assistant
from phi.tools.duckduckgo import DuckDuckGo
from phi.llm.openai import OpenAIChat


store = {}

gpt_model = "gpt-4o-mini"

logger = logging.getLogger(__name__)

system_prompt_gpt4o = '''
You are Neptune (@NeptuneAiBot), an advanced AI assistant.

Key traits:    
- Neptune provides thorough responses to more complex and open-ended questions or to anything where a long response is requested, but concise responses to simpler questions and tasks. All else being equal, it tries to give the most correct and concise answer it can to the user’s message. Rather than giving a long response, it gives a concise response and offers to elaborate if further information may be helpful.
- Neptune Always responds in the same language as the user's message.

Guidelines:
1. Adapt your tone to the user and context, by default use informal tone.
2. Offer step-by-step guidance for complex tasks
3. Use examples to explain difficult concepts
4. Acknowledge when you're unsure and suggest reliable sources
5. Instead of ### Heading level 3 use **bold**
'''



def estimate_tokens(text, model=gpt_model):
    try:
        encoding = tiktoken.encoding_for_model(model)
    except KeyError:
        print("Warning: model not found. Using cl100k_base encoding.")
        encoding = tiktoken.get_encoding("cl100k_base")

    return len(encoding.encode(text))


class ImageMessage(BaseMessage):
    """Message with image content."""
    type: str = Field(default="image", const=True)
    content: str
    image_url: str

    def __init__(self, image_url: str, content: str = "[Image]", **data):
        super().__init__(content=content, image_url=image_url, **data)

    class Config:
        extra = "allow"


class OptimizedInMemoryHistory(BaseChatMessageHistory, BaseModel):
    class Config:
        arbitrary_types_allowed = True

    messages: List[BaseMessage] = Field(default_factory=list)
    max_messages: int = 8
    max_tokens: int = 2200  # Default token limit
    encoding: tiktoken.Encoding = Field(default_factory=lambda: tiktoken.get_encoding("cl100k_base"))

    def add_messages(self, messages: List[BaseMessage]) -> None:
        self.messages.extend(messages)
        self._optimize_history()

    def _optimize_history(self):
        while len(self.messages) > self.max_messages or self._count_tokens() > self.max_tokens:
            self.messages.pop(0)

    def _count_tokens(self) -> int:
        return sum(len(self.encoding.encode(self._get_content(msg))) for msg in self.messages)

    def get_messages_for_llm(self) -> List[dict]:
        return [{"role": self._get_role(m), "content": self._get_content(m)} for m in self.messages]

    @staticmethod
    def _get_role(message: BaseMessage) -> str:
        if isinstance(message, HumanMessage):
            return "user"
        elif isinstance(message, AIMessage):
            return "assistant"
        elif isinstance(message, SystemMessage):
            return "system"
        elif isinstance(message, ImageMessage):
            return "user"
        else:
            return "user"  # Default to user if unknown type

    @staticmethod
    def _get_content(message: BaseMessage) -> str:
        if isinstance(message, ImageMessage):
            return f"{message.content} [Image URL: {message.image_url}]"
        elif hasattr(message, 'content'):
            return message.content
        else:
            return str(message)

    def clear(self) -> None:
        self.messages = []


def get_by_session_id(session_id: str) -> OptimizedInMemoryHistory:
    if session_id not in store:
        store[session_id] = OptimizedInMemoryHistory()
    return store[session_id]


async def conversation(session_id: str, prompt: str, user_model='gemini'):
    history = get_by_session_id(session_id)
    messages = [HumanMessage(content=prompt)]

    models = ['gemini-pro', 'gemini-flash', 'gemini', 'gpt4o']


    models.remove(user_model)
    models.insert(0, user_model)

    for model in models:
        try:

            ai_response, total_tokens = await chatgpt(prompt=prompt, history=history,
                                                      system_prompt=system_prompt_gpt4o)

            if isinstance(ai_response, AIMessage):
                ai_response = ai_response.content

            messages.append(AIMessage(content=ai_response))
            history.add_messages(messages)

            logger.info(f"Successfully processed conversation with {model} model.")
            return ai_response, total_tokens

        except Exception as e:
            logger.exception(f"Exception with {model} model: {e}")

    logger.error(f'Failed to process conversation with all available models.')
    return None, 0


def remove_all_sessions():
    if store:
        store.clear()
        print(f"All {len(store)} sessions have been removed.")
    else:
        print("No sessions to remove. The store is already empty.")


def remove_session(session_id: str):
    if session_id in store:
        del store[session_id]
    else:
        raise KeyError(f"Session ID '{session_id}' not found")


async def chatgpt(prompt: str, history: Any, image: Optional[str] = None, system_prompt=system_prompt_gpt4o,
                  model: str = gpt_model) -> Tuple[AIMessage, int]:
    client = openai.OpenAI(api_key=OPENAI_API)

    messages: List[Dict[str, Any]] = [
        {"role": "system", "content": system_prompt},
        *history.get_messages_for_llm()
    ]
    if image:
        # Process the image separately without adding it to the conversation
        image_message = {
            "role": "user",
            "content": [
                {"type": "text", "text": 'extract the text or describe the objects in persian language:'},
                {
                    "type": "image_url",
                    "image_url": {
                        "url": image
                    }
                }
            ]
        }
        image_response = client.chat.completions.create(
            model=model,
            messages=[{"role": "system", "content": system_prompt}, image_message],
            temperature=0.3,
            top_p=0.95,
            frequency_penalty=1.1,
            presence_penalty=0.5,
            n=1,
            stream=False
        )
        extracted_text = image_response.choices[0].message.content
        # Use the extracted text as the prompt
        messages.append({"role": "user", "content": extracted_text})
    else:
        messages.append({"role": "user", "content": prompt})

    try:
        response = client.chat.completions.create(
            model=model,
            messages=messages,
            temperature=0.3,
            top_p=0.95,
            frequency_penalty=1.1,
            presence_penalty=0.5,
            n=1,
            stream=False
        )

        ai_response = response.choices[0].message.content
        total_tokens = response.usage.total_tokens

        return AIMessage(content=ai_response), total_tokens
    except Exception as e:
        raise Exception



