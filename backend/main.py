from contextlib import asynccontextmanager
from pathlib import Path
from fastapi import FastAPI, HTTPException, Depends
from fastapi.security import HTTPBearer
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles
import jwt

from backend import database as db
from backend.forecast import available_methods
from backend.schemas import ExpenseCreate, LoginRequest, ClientSettings
from backend.analysis import (
    analyze_expense,
    detect_anomalies,
    forecast_expenses,
    analyze_budget
)
from backend.security import (
    create_token,
    decode_token,
    verify_password,
    jwt_secret
)


@asynccontextmanager
async def lifespan(app: FastAPI):
    jwt_secret()
    db.create_database()
    db.create_saas_tables()
    db.seed_demo_users()
    yield


app = FastAPI(title="HELA API", lifespan=lifespan)

bearer = HTTPBearer(auto_error=False)


def current_user(credentials=Depends(bearer)):

    if credentials is None:
        raise HTTPException(
            401,
            "Prisijunkite",
            headers={"WWW-Authenticate": "Bearer"}
        )

    try:
        user_id = decode_token(credentials.credentials)

    except (jwt.InvalidTokenError, ValueError, TypeError):
        raise HTTPException(
            401,
            "Netinkamas tokenas",
            headers={"WWW-Authenticate": "Bearer"}
        )

    user = db.get_user_by_id(user_id)

    if not user:
        raise HTTPException(
            401,
            "Naudotojas nerastas",
            headers={"WWW-Authenticate": "Bearer"}
        )

    return user


def check_client(user, client_id):

    if user["client_id"] != client_id:
        raise HTTPException(403, "Prieiga draudžiama")


def admin_only(user=Depends(current_user)):

    if user["role"] != "admin":
        raise HTTPException(
            403,
            "Reikalingos administratoriaus teisės"
        )

    return user


@app.get("/")
def home():
    return {"message": "HELA sistema veikia!"}


@app.post("/login")
def login(data: LoginRequest):

    user = db.get_user_by_name(data.username)

    if not user or not verify_password(
        data.password,
        user["password_hash"]
    ):
        raise HTTPException(
            401,
            "Neteisingi prisijungimo duomenys"
        )

    return {
        "access_token": create_token(user["id"]),
        "token_type": "bearer"
    }


@app.get("/me")
def me(user=Depends(current_user)):
    return user


@app.get("/clients")
def read_clients(user=Depends(current_user)):

    return [
        client for client in db.get_clients()
        if client["id"] == user["client_id"]
    ]


@app.post("/expense")
def create_expense(
    expense: ExpenseCreate,
    user=Depends(current_user)
):

    check_client(user, expense.client_id)

    try:
        expense_id = db.add_expense(
            expense.client_id,
            expense.amount,
            expense.category,
            expense.description,
            expense.spent_on.isoformat()
        )

    except ValueError as error:
        raise HTTPException(400, str(error))

    return {
        "message": "Išlaida sėkmingai pridėta",
        "expense_id": expense_id
    }


@app.get("/expenses/{client_id}")
def read_expenses(
    client_id: int,
    user=Depends(current_user)
):

    check_client(user, client_id)

    return db.get_expenses(client_id)


@app.put("/expenses/{expense_id}")
def edit_expense(
    expense_id: int,
    expense: ExpenseCreate,
    user=Depends(current_user)
):

    check_client(user, expense.client_id)

    try:
        updated = db.update_expense(
            expense_id,
            expense.client_id,
            expense.amount,
            expense.category,
            expense.description,
            expense.spent_on.isoformat()
        )

    except ValueError as error:
        raise HTTPException(400, str(error))

    if not updated:
        raise HTTPException(404, "Išlaida nerasta")

    return {
        "message": "Išlaida sėkmingai atnaujinta"
    }


@app.delete("/expenses/{expense_id}")
def remove_expense(
    expense_id: int,
    client_id: int,
    user=Depends(admin_only)
):

    check_client(user, client_id)

    if not db.delete_expense(expense_id, client_id):
        raise HTTPException(404, "Išlaida nerasta")

    return {
        "message": "Išlaida sėkmingai ištrinta"
    }


@app.get("/analysis/{client_id}")
def get_analysis(
    client_id: int,
    user=Depends(current_user)
):

    check_client(user, client_id)

    expenses = db.get_expenses(client_id)

    return analyze_expense(expenses)


@app.get("/anomalies/{client_id}")
def get_anomalies(
    client_id: int,
    user=Depends(current_user)
):

    check_client(user, client_id)

    expenses = db.get_expenses(client_id)
    settings = db.get_settings(client_id)

    return {
        "client_id": client_id,
        "anomalies": detect_anomalies(
            expenses,
            settings["sensitivity"]
        )
    }


@app.get("/forecast-methods")
def get_forecast_methods(
    user=Depends(current_user)
):

    return available_methods()


@app.get("/forecast/{client_id}")
def get_forecast(
    client_id: int,
    user=Depends(current_user)
):

    check_client(user, client_id)

    expenses = db.get_expenses(client_id)
    settings = db.get_settings(client_id)

    return {
        "client_id": client_id,
        **forecast_expenses(
            expenses,
            settings["forecast_method"]
        )
    }


@app.get("/budget/{client_id}")
def get_budget(
    client_id: int,
    user=Depends(current_user)
):

    check_client(user, client_id)

    expenses = db.get_expenses(client_id)
    settings = db.get_settings(client_id)

    try:
        result = analyze_budget(
            expenses,
            settings["budget"],
            settings["forecast_method"]
        )

    except ValueError as error:
        raise HTTPException(400, str(error))

    return {
        "client_id": client_id,
        **result
    }


@app.get("/settings/{client_id}")
def read_settings(
    client_id: int,
    user=Depends(current_user)
):

    check_client(user, client_id)

    return db.get_settings(client_id)


@app.put("/settings/{client_id}")
def change_settings(
    client_id: int,
    settings: ClientSettings,
    user=Depends(admin_only)
):

    check_client(user, client_id)

    return db.update_settings(
        client_id,
        settings.budget,
        settings.forecast_method,
        settings.sensitivity
    )


FRONTEND_DIR = (
    Path(__file__).resolve().parent.parent / "frontend"
)

app.mount(
    "/ui",
    StaticFiles(directory=FRONTEND_DIR),
    name="ui"
)


@app.get("/app")
def show_frontend():

    return FileResponse(
        FRONTEND_DIR / "index.html"
    )
