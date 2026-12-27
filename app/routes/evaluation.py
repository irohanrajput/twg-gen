from fastapi import APIRouter

from app.dependencies import SessionDep
from app.schemas.auth import EvalTokenIn, TokenOut
from app.services import evaluation

router = APIRouter(prefix="/api/eval", tags=["evaluation"])


@router.post("/token")
def create_eval_token(data: EvalTokenIn, session: SessionDep) -> TokenOut:
    return TokenOut(token=evaluation.create_eval_token(session, data))
