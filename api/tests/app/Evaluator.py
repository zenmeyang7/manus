from openai import OpenAI
from dotenv import load_dotenv
import os
from .models import Benchmark
from app.interface.endpoints.session_routes import chat
from app.interface.schemas.session import ChatRequest
from tests.conftest import client
import json
from typing import Optional

load_dotenv()
api_key = os.getenv("DEEPSEEK_API_KEY")
Test_Client = client()

client = OpenAI(
    api_key=api_key,
    base_url="https://api.deepseek.com"
)

async def generate_real(session_id:id,request:ChatRequest):
    resp =  Test_Client.get(f'/api/v1/sessions/{session_id}/chat',json=request.model_dump(mode="json"))
    resp.raise_for_status()
    final_answer: Optional[str] = None
    for line in resp.text.splitlines():
        if not line.startswith("data:"):
            continue                      # 跳过空行和 ": ping" 心跳
        data = json.loads(line[len("data:"):].strip())
        if data.get("role") == "assistant" and data.get("message"):
            final_answer = data["message"]  # 后面的会覆盖前面的
    return final_answer
   


async def llm_as_judge(benchmark:Benchmark):
    pass