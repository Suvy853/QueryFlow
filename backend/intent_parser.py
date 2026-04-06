import anthropic
import json
import os

client = anthropic.Anthropic(api_key=os.getenv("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"))

INTENT_PARSER_PROMPT = """You are an intent parser for a financial database chatbot.

Analyze the question and return JSON with:
{
    "intent": "what user wants",
    "entities": ["relevant", "entities"],
    "filters": {}
}

Return ONLY valid JSON, no other text."""

def parse_intent(question: str) -> dict:
    try:
        message = client.messages.create(
            model="claude-opus-4-6",
            max_tokens=500,
            messages=[
                {
                    "role": "user",
                    "content": f"{INTENT_PARSER_PROMPT}\n\nQuestion: {question}"
                }
            ]
        )
        
        # Extract text from response
        response_text = ""
        for block in message.content:
            if hasattr(block, 'text'):
                response_text = block.text  # type: ignore
                break
        
        if not response_text:
            raise Exception("No response from Claude")
        
        try:
            return json.loads(response_text)
        except json.JSONDecodeError:
            return {"intent": response_text, "entities": [], "filters": {}}
    
    except Exception as e:
        raise Exception(f"Intent parsing failed: {str(e)}")