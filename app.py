import os
from urllib.parse import quote
import requests
from flask import Flask, session, redirect, request, render_template
from dotenv import load_dotenv
from authlib.integrations.flask_client import OAuth

load_dotenv()

app = Flask(__name__)
app.config["SECRET_KEY"] = os.getenv("SECRET_KEY", "")
app.config["SESSION_PERMANENT"] = False

app_base_url = os.getenv("APP_BASE_URL", "http://127.0.0.1:5000").rstrip("/")
auth0_callback_url = os.getenv("AUTH0_CALLBACK_URL", f"{app_base_url}/callback")

oauth = OAuth(app)

auth0 = oauth.register(
    "auth0",
    client_id=os.getenv("AUTH0_CLIENT_ID"),
    client_secret=os.getenv("AUTH0_CLIENT_SECRET"),
    server_metadata_url=f"https://{os.getenv('AUTH0_DOMAIN')}/.well-known/openid-configuration",
    client_kwargs={
        "scope": "openid profile email"
    }
)

# =========================
# HOME
# =========================
@app.route("/")
def home():
    user = session.get("user")
    documento = session.get("documento")

    return render_template(
        "home.html",
        user=user,
        documento=documento
    )


# =========================
# LOGIN
# =========================
@app.route("/login")
def login():
    return auth0.authorize_redirect(
        redirect_uri=auth0_callback_url
    )


# =========================
# CALLBACK
# =========================
@app.route("/callback")
def callback():
    token = auth0.authorize_access_token()
    userinfo = token.get("userinfo")
    if not userinfo:
        resp = auth0.get("userinfo", token=token)
        resp.raise_for_status()
        userinfo = resp.json()

    session["user"] = userinfo

    return redirect("/documento")


# =========================
# FORMULARIO
# =========================
@app.route("/documento")
def documento():
    user = session.get("user")

    if not user:
        return redirect("/login")

    return render_template("documento.html")

# =========================
# GUARDAR
# =========================
@app.route("/guardar_documento", methods=["POST"])
def guardar_documento():
    user = session.get("user")

    if user is None:
        return redirect("/login")

    nombre = request.form["nombre"]
    tipo = request.form["tipo"]
    numero = request.form["numero"]

    # Guardar en sesión local
    session["documento"] = {
        "tipo": tipo,
        "numero": numero
    }

    user_id = user["sub"]

    # Obtener token de administración de Auth0
    token_response = requests.post(
        f"https://{os.getenv('AUTH0_DOMAIN')}/oauth/token",
        json={
            "client_id": os.getenv("AUTH0_CLIENT_ID"),
            "client_secret": os.getenv("AUTH0_CLIENT_SECRET"),
            "audience": f"https://{os.getenv('AUTH0_DOMAIN')}/api/v2/",
            "grant_type": "client_credentials"
        }
    )

    token_json = token_response.json()

    access_token = token_json.get("access_token")

    if access_token:
        requests.patch(
            f"https://{os.getenv('AUTH0_DOMAIN')}/api/v2/users/{user_id}",
            headers={
                "Authorization": f"Bearer {access_token}",
                "Content-Type": "application/json"
            },
            json={
                "name": nombre,
                "user_metadata": {
                "nombre_completo": nombre,
                "tipo_documento": tipo,
                "numero_documento": numero
            }
          }
        )

    # Actualizar sesión local
    session["user"]["name"] = nombre

    return redirect("/")


# =========================
# LOGOUT
# =========================
@app.route("/logout")
def logout():
    session.clear()

    return redirect(
        f"https://{os.getenv('AUTH0_DOMAIN')}/v2/logout?"
        f"client_id={os.getenv('AUTH0_CLIENT_ID')}&"
        f"returnTo={quote(app_base_url, safe='')}"
    )


if __name__ == "__main__":
    app.run(debug=True, port=int(os.getenv("PORT", "5000")))
