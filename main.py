from fastapi import FastAPI,  HTTPException
import uvicorn, os
from pydantic import BaseModel
import psycopg
from sicret import password as password_dckr

app = FastAPI()
current_path = os.getcwd()

conn = psycopg.connect(host="host.docker.internal", port=5432, dbname="postgres_password_db", user="aqua", password=password_dckr)

with conn.cursor() as cur:
    cur.execute("""
        CREATE TABLE IF NOT EXISTS passwords (
        id SERIAL PRIMARY KEY,
        service VARCHAR(255) NOT NULL,
        login VARCHAR(255) NOT NULL,
        password VARCHAR(255) NOT NULL
        );
    """)

@app.get("/data", tags=["show all services {}"], summary="найти все сервисы")
def main():
    with conn.cursor() as cur:
        cur.execute("SELECT * FROM passwords;")

        rows = cur.fetchall()
        if not rows:
            raise HTTPException(
                status_code=404,
                detail="No services found in database"
            )
        data = []
        for row in rows:
            data.append({
                "id": row[0],
                "service": row[1],
                "login": row[2],
                "password": row[3]
            })

        return {"data": data}

@app.get("/data/{service_id}", tags=["show service by id {}"], summary="найти сервис по id")
def get_service(service_id: int):
    with conn.cursor() as cur:
        cur.execute("""
        SELECT * FROM passwords WHERE id = %s;
        """, (service_id,))
        row = cur.fetchone()

        if not row:
            raise HTTPException(
                status_code=404,
                detail="Service not found"
            )

        return {
            "id": row[0],
            "service": row[1],
            "login": row[2],
            "password": row[3]
        }

class NewService(BaseModel):
    service: str
    login: str
    password: str

@app.post("/data",tags=["add new service"], summary="добавить сервис")
def create_service(service: NewService):
    with conn.cursor() as cur:
        cur.execute("""
        INSERT INTO passwords (service, login, password)
        VALUES (%s, %s, %s);
        """,
        (service.service, service.login, service.password)
        )
        conn.commit()
        return {"success": True, "message": "сервис добавлен"}




@app.get("/data/{service_id}", tags=["show password by id"], summary="достать пароль")
def find_service(service_id: int):
    with conn.cursor() as cur:
        cur.execute("""
            SELECT * FROM passwords
            WHERE id = %s;
        """, (service_id,))

        row = cur.fetchone()

        if row is None:
            raise HTTPException(status_code=404, detail="Service not found")

        return {
            "password": row[0]
        }


@app.post("/delete", tags=["delete service"], summary="удалить сервис")
def delete_service(service_id: int):
    with conn.cursor() as cur:
        cur.execute("""
            DELETE FROM passwords WHERE id = %s;
        """, (service_id,))
        conn.commit()

class NewPassword(BaseModel):
    password: str
    id: int


@app.post("/change/password", tags=["change password"])
def change_password(new_pass: NewPassword):
    with conn.cursor() as cur:
        cur.execute("""
            UPDATE passwords
            SET password = %s
            WHERE id = %s;
        """, (new_pass.password, new_pass.id))

        if cur.rowcount == 0:
            raise HTTPException(
                status_code=404,
                detail="Service not found"
            )

        conn.commit()

    return {"success": True}


if __name__ == "__main__":uvicorn.run("main:app", reload=True)

