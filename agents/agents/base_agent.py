from langchain_openai import ChatOpenAI
from langchain_google_genai import ChatGoogleGenerativeAI
from langchain_core.language_models import BaseLanguageModel
import os
import json

def build_llm():
    """Build the LLM instance based on available API keys."""
    # Try OpenAI first
    if os.getenv("OPENAI_API_KEY"):
        return ChatOpenAI(model="gpt-4", temperature=0)
    
    # Try Google API key from config file
    try:
        with open('./config/api_config.json') as f:
            api_config = json.load(f)
            if api_config.get("api_key"):
                return ChatGoogleGenerativeAI(model="gemini-pro", temperature=0)
    except (FileNotFoundError, json.JSONDecodeError):
        pass
    
    # Fall back to a simple mock LLM for testing
    class MockLLM:
        def invoke(self, input_data):
            return {"output": f"Mock response for: {input_data.get('input', 'No input')}"}
        
        def __call__(self, input_data):
            return self.invoke(input_data)
    
    return MockLLM()
