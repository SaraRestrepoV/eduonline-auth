import os
from flask import Flask, session, redirect, request
from dotenv import load_dotenv
from authlib.integrations.flask_client import OAuth

load_dotenv()

app = Flask(__name__)
app.secret_key = "eduonline_super_secret_key_123"

oauth = OAuth(app)

auth0 = oauth.register(
    "auth0",
    client_id=os.getenv("AUTH0_CLIENT_ID"),
    client_secret=os.getenv("AUTH0_CLIENT_SECRET"),
    server_metadata_url=f'https://{os.getenv("AUTH0_DOMAIN")}/.well-known/openid-configuration',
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

    if user:
        documento = session.get("documento")

        if documento:
            return f"""
            <h1>Bienvenido a EduOnline</h1>
            <h2>{user['name']}</h2>
            <p>{user['email']}</p>
            <p>Tipo documento: {documento['tipo']}</p>
            <p>Número documento: {documento['numero']}</p>
            <a href='/logout'>Cerrar sesión</a>
            """

        return f"""
        <h1>Bienvenido a EduOnline</h1>
        <h2>{user['name']}</h2>
        <p>{user['email']}</p>
        <a href='/documento'>Completar perfil</a><br><br>
        <a href='/logout'>Cerrar sesión</a>
        """

    return """
    <h1>EduOnline</h1>
    <a href='/login'>Iniciar sesión</a>
    """

# =========================
# LOGIN
# =========================
@app.route("/login")
def login():
    return auth0.authorize_redirect(
        redirect_uri="http://localhost:5000/callback"
    )

# =========================
# CALLBACK
# =========================
@app.route("/callback")
def callback():
    token = auth0.authorize_access_token()
    session["user"] = token["userinfo"]
    return redirect("/documento")

# =========================
# FORMULARIO DOCUMENTO
# =========================
@app.route("/documento")
def documento():
    return """
    <h1>Completar Perfil</h1>

    <form action="/guardar_documento" method="post">
        <label>Tipo de documento:</label><br>
        <select name="tipo">
            <option value="CC">CC</option>
            <option value="TI">TI</option>
            <option value="CE">CE</option>
        </select><br><br>

        <label>Número de documento:</label><br>
        <input type="text" name="numero"><br><br>

        <button type="submit">Guardar</button>
    </form>
    """

# =========================
# GUARDAR DOCUMENTO
# =========================
@app.route("/guardar_documento", methods=["POST"])
def guardar_documento():
    tipo = request.form.get("tipo")
    numero = request.form.get("numero")

    session["documento"] = {
        "tipo": tipo,
        "numero": numero
    }

    return redirect("/")

# =========================
# LOGOUT
# =========================
@app.route("/logout")
def logout():
    session.clear()

    return redirect(
        f"https://{os.getenv('AUTH0_DOMAIN')}/v2/logout?"
        f"returnTo=http://localhost:5000&"
        f"client_id={os.getenv('AUTH0_CLIENT_ID')}"
    )

if __name__ == "__main__":
    app.run(debug=True)