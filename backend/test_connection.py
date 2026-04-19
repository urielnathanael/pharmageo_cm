import httpx
import anyio

async def test_api():
    async with httpx.AsyncClient() as client:
        try:
            response = await client.get("http://127.0.0.1:8001/api/v1/health")
            print(f"Health check status: {response.status_code}")
            print(f"Response: {response.json()}")
        except Exception as e:
            print(f"Connection failed: {e}")

if __name__ == "__main__":
    anyio.run(test_api)
