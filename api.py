"""
api.py — ShowRunner Agent FastAPI Backend

Endpoints:
  POST /recommend  — Run the multi-agent crew for a customer query
  GET  /health     — Health check
"""

import asyncio

from fastapi import FastAPI, HTTPException
from pydantic import BaseModel
from crew import run
import uvicorn

app = FastAPI(
    title="ShowRunner Show Recommendation Agent",
    description="Multi-agent AI system for Las Vegas show recommendations and upsells",
    version="1.0.0",
)


class RecommendRequest(BaseModel):
    query: str


class RecommendResponse(BaseModel):
    success: bool
    data: dict
    query: str


@app.get("/health")
def health():
    return {"status": "ok", "service": "ShowRunner Agent API"}


@app.post("/recommend", response_model=RecommendResponse)
async def recommend(request: RecommendRequest):
    if not request.query or len(request.query.strip()) < 5:
        raise HTTPException(status_code=400, detail="Query must be at least 5 characters")

    try:
        # crew.kickoff() is synchronous and long-running (~30-60s).
        # asyncio.to_thread() runs it in a thread pool so the FastAPI event
        # loop stays free to handle other requests during execution.
        result = await asyncio.to_thread(run, request.query.strip())
        return RecommendResponse(
            success=True,
            data=result,
            query=request.query,
        )
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Agent error: {str(e)}")


if __name__ == "__main__":
    uvicorn.run("api:app", host="0.0.0.0", port=8000, reload=True)
