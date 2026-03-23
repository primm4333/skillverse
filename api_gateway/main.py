from fastapi import FastAPI, Request, Response, HTTPException
import httpx

app = FastAPI(title="API Gateway")

SERVICE_MAP = {
    "students": "http://localhost:8001",
    "courses": "http://localhost:8002",
    "enrollments": "http://localhost:8003",
    "assignments": "http://localhost:8004",
    "grades": "http://localhost:8005",
    "feedbacks": "http://localhost:8006",
}

async def forward_request(request: Request, target_url: str):
    async with httpx.AsyncClient() as client:
        headers = {k: v for k, v in request.headers.items() if k.lower() != "host"}
        body = await request.body()
        url = httpx.URL(target_url)
        if request.query_params:
            url = url.copy_with(query=request.query_params)
        
        resp = await client.request(
            method=request.method,
            url=str(url),
            headers=headers,
            content=body if request.method in ["POST", "PUT", "PATCH"] else None,
        )
        return Response(
            content=resp.content,
            status_code=resp.status_code,
            headers=dict(resp.headers),
            media_type=resp.headers.get("content-type")
        )

@app.api_route("/api/students{path:path}", methods=["GET", "POST", "PUT", "DELETE"])
async def proxy_students(request: Request, path: str = ""):
    return await forward_request(request, f"http://localhost:8001/api/students{path}")

@app.api_route("/api/courses{path:path}", methods=["GET", "POST", "PUT", "DELETE"])
async def proxy_courses(request: Request, path: str = ""):
    return await forward_request(request, f"http://localhost:8002/api/courses{path}")

@app.api_route("/api/enrollments{path:path}", methods=["GET", "POST", "PUT", "DELETE"])
async def proxy_enrollments(request: Request, path: str = ""):
    return await forward_request(request, f"http://localhost:8003/api/enrollments{path}")

@app.api_route("/api/assignments{path:path}", methods=["GET", "POST", "PUT", "DELETE"])
async def proxy_assignments(request: Request, path: str = ""):
    return await forward_request(request, f"http://localhost:8004/api/assignments{path}")

@app.api_route("/api/grades{path:path}", methods=["GET", "POST", "PUT", "DELETE"])
async def proxy_grades(request: Request, path: str = ""):
    return await forward_request(request, f"http://localhost:8005/api/grades{path}")

@app.api_route("/api/feedbacks{path:path}", methods=["GET", "POST", "PUT", "DELETE"])
async def proxy_feedbacks(request: Request, path: str = ""):
    return await forward_request(request, f"http://localhost:8006/api/feedbacks{path}")

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000)