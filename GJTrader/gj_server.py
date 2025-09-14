import os
import logging
import sys
from typing import Optional

# 添加 mytrader 到系统 PATH
current_dir = os.path.dirname(os.path.abspath(__file__))
parent_dir = os.path.dirname(current_dir)
if parent_dir not in sys.path:
    sys.path.insert(0, parent_dir)

from fastapi import FastAPI, Depends, HTTPException, status, Header
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
from dotenv import load_dotenv
from gj_tader import get_instance
from gj_util import setup_logging

app = FastAPI()
logger = logging.getLogger(__name__)
setup_logging('fastapi.log')

load_dotenv()
account, password, exe_path, api_token = (
    os.getenv('ACCOUNT'), 
    os.getenv('PASSWORD'), 
    os.getenv('EXE_PATH'),
    os.getenv('API_TOKEN', 'sk-1234')  # 从环境变量获取token，默认值仅用于开发
)

# 如果没有设置API_TOKEN，生成一个警告
if api_token == 'default_token':
    logger.warning("Using default API token. This is not secure for production!")

# 设置HTTPBearer认证
security = HTTPBearer()

async def verify_token(credentials: HTTPAuthorizationCredentials = Depends(security)):
    """验证Token"""
    if credentials.scheme != "Bearer":
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid authentication scheme",
            headers={"WWW-Authenticate": "Bearer"},
        )
    
    if credentials.credentials != api_token:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid token",
            headers={"WWW-Authenticate": "Bearer"},
        )
    
    return credentials.credentials



@app.get("/")
def read_root():
    return {'It is running...'}

@app.get("/refresh")
def refresh(token: str = Depends(verify_token)):
    get_instance().refresh()
    return {"message": "Refresh successful"}

@app.post("/balance")
def get_balance(token: str = Depends(verify_token)):
    return get_instance().balance

@app.post("/position")
def get_position(token: str = Depends(verify_token)):
    return get_instance().position

@app.post("/buy")
def buy(security: str, price: float, amount: int, token: str = Depends(verify_token)):
    return get_instance().buy(security, price, amount)

@app.post("/buy_margin")
def buy_margin(security: str, price: float, amount: int, token: str = Depends(verify_token)):
    return get_instance().buy_margin(security, price, amount)

@app.post("/sell")
def sell(security: str, price: float, amount: int, token: str = Depends(verify_token)):
    return get_instance().sell(security, price, amount)

if __name__ == "__main__":
    import uvicorn
    uvicorn.run("gj_server:app", host="0.0.0.0", port=8000, reload=True)