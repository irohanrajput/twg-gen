from fastapi import APIRouter

from app.dependencies import SessionDep
from app.schemas import EvalTokenIn, TokenOut
from app.services import auth

router = APIRouter(prefix="/api/eval", tags=["evaluation"])


@router.post("/token")
def create_eval_token(data: EvalTokenIn, session: SessionDep) -> TokenOut:
    return TokenOut(token=auth.create_eval_token(session, data))
