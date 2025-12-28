import os
from fastapi import FastAPI, Depends  # type: ignore
from fastapi.responses import PlainTextResponse  # type: ignore
from openai import OpenAI  # type: ignore
from openai.types.chat import ChatCompletionMessageParam
from fastapi.responses import StreamingResponse
from fastapi_clerk_auth import ClerkConfig, ClerkHTTPBearer, HTTPAuthorizationCredentials

app = FastAPI()

jwks_url = os.getenv("CLERK_JWKS_URL")
if jwks_url is None:
    raise ValueError("CLERK_JWKS_URL environment variable is not set")
clerk_config = ClerkConfig(jwks_url=jwks_url)

clerk_guard = ClerkHTTPBearer(clerk_config)

@app.get("/api", response_class=PlainTextResponse)
def idea(creds: HTTPAuthorizationCredentials = Depends(clerk_guard)):
    try:
        if creds.decoded is None:
            raise ValueError("Decoded credentials are missing")
        user_id = creds.decoded["sub"]

        client = OpenAI()

        #TODO: Change content when something good comes up
        messages: list[ChatCompletionMessageParam] = [
            {"role": "user", "content": "Come up with a new business idea for AI Agents. Center it around architecture. Formatted with headings, sub-headings, and bullet points."}
        ]

        stream = client.chat.completions.create(model="gpt-5-nano", messages=messages, stream=True)

        def event_stream():
            for chunk in stream:
                text = chunk.choices[0].delta.content
                if text:
                    lines = text.split("\n")
                    for line in lines:
                        yield f"data: {line}\n"
                    yield "\n"

        return StreamingResponse(event_stream(), media_type="text/event-stream")
    except Exception as e:
        return f"Error: {str(e)}"
