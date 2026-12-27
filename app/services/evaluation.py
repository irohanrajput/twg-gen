from sqlalchemy.orm import Session

from app.core.constants import DEFAULT_ADDRESS
from app.core.logs import log_event
from app.schemas.auth import EvalTokenIn
from app.schemas.users import ProfileIn
from app.services.tokens import create_token
from app.services.users import create_user


def create_eval_token(session: Session, data: EvalTokenIn) -> str:
    profile = ProfileIn(
        address=DEFAULT_ADDRESS,
        city=data.city,
        diet=data.diet,
        allergens=data.allergens,
        default_budget=data.budget,
    )
    user = create_user(session, profile, is_eval=True)
    log_event("eval_user_created", user_id=user.id)
    return create_token(user.id)
