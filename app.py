import os
import requests
from flask import Flask, session, redirect, request, render_template
from dotenv import load_dotenv
from authlib.integrations.flask_client import OAuth

load_dotenv()

app = Flask(__name__)
app.config["SECRET_KEY"] = "eduonline_super_secret_key_123"
app.config["SESSION_PERMANENT"] = False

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
        redirect_uri="http://127.0.0.1:5000/callback"
    )


# =========================
# CALLBACK
# =========================
@app.route("/callback")
def callback():
    token = auth0.authorize_access_token()

    print("TOKEN USERINFO:", token.get("userinfo"))

    session["user"] = token["userinfo"]

    print("SESSION AFTER CALLBACK:", session.get("user"))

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
    print("ENTRÓ A GUARDAR")

    user = session.get("user")
    print("USER:", user)

    if user is None:
        return redirect("/login")

    nombre = request.form["nombre"]
    tipo = request.form["tipo"]
    numero = request.form["numero"]

    print(nombre, tipo, numero)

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
    print("TOKEN RESPONSE:", token_json)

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
        f"returnTo=http://127.0.0.1:5000"
    )


if __name__ == "__main__":
    app.run(debug=True)