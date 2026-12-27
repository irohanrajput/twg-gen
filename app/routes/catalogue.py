from fastapi import APIRouter

from app.dependencies import SessionDep
from app.services import catalogue

router = APIRouter(prefix="/api/catalogue", tags=["catalogue"])


@router.get("/cities")
def get_cities(session: SessionDep) -> list[str]:
    return catalogue.list_cities(session)


@router.get("/allergens")
def get_allergens(session: SessionDep) -> list[str]:
    return catalogue.list_allergens(session)
