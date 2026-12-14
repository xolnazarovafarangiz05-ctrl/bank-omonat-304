from fastapi import FastAPI
from pydantic import BaseModel

app = FastAPI()

class CalcIn(BaseModel):
    principal: float
    rate: float
    months: int

@app.get("/health")
def health():
    return {"status": "ok", "service": "interest-microservice"}

@app.post("/api/v1/calculate-interest")
def calc_interest(data: CalcIn):
    intr = round(data.principal * (data.rate / 100) * (data.months / 12), 2)
    tot = round(data.principal + intr, 2)
    return {"principal": data.principal, "interest": intr, "total": tot}
