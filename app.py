import base64
from hashlib import pbkdf2_hmac
import json
from cryptography.fernet import Fernet, InvalidToken
import streamlit as st
from streamlit_js_eval import get_cookie, set_cookie

st.set_page_config(page_title="Mi Bóveda", page_icon="🗄️")
st.title("🗄️ Gestor de Contraseñas y Llaves")
st.caption("Bóveda cifrada guardada únicamente en la memoria de este dispositivo.")


# --- CIFRADO REAL ---
def obtener_cifrador(clave_maestra: str) -> Fernet:
  salt = b"boveda_privada_pau_2027"
  kdf = pbkdf2_hmac("sha256", clave_maestra.encode(), salt, 100_000, dklen=32)
  return Fernet(base64.urlsafe_b64encode(kdf))


clave_maestra = st.text_input(
    "Introduce tu Contraseña Maestra:", type="password"
)

if clave_maestra:
  cifrador = obtener_cifrador(clave_maestra)
  datos_guardados = get_cookie("boveda_claves_pau")
  boveda = {}

  if datos_guardados:
    try:
      texto_descifrado = cifrador.decrypt(datos_guardados.encode()).decode()
      boveda = json.loads(texto_descifrado)
    except InvalidToken:
      st.error("❌ Contraseña Maestra incorrecta para este dispositivo.")
      st.stop()

  # --- GUARDAR NUEVA CLAVE ---
  with st.expander("➕ Añadir nueva contraseña o llave", expanded=not bool(boveda)):
    servicio = st.text_input("Servicio o etiqueta (ej. GitHub, Wi-Fi, Correo)")
    usuario = st.text_input("Usuario / Email (opcional)")
    secreto = st.text_input("Contraseña o llave de acceso", type="password")

    if st.button("Guardar en este dispositivo", type="primary"):
      if servicio and secreto:
        boveda[servicio] = {"usuario": usuario, "secreto": secreto}
        cifrado = cifrador.encrypt(json.dumps(boveda).encode()).decode()
        set_cookie("boveda_claves_pau", cifrado, duration_days=365)
        st.success(f"✅ '{servicio}' guardado.")
        st.rerun()
      else:
        st.warning("⚠️ Escribe al menos el nombre del servicio y la contraseña.")

  # --- VER Y BUSCAR CLAVES ---
  if boveda:
    busqueda = st.text_input("🔍 Buscar servicio...", "").lower()
    for serv, info in list(boveda.items()):
      if busqueda in serv.lower():
        with st.container(border=True):
          st.markdown(f"**{serv}**" + (f" — `{info['usuario']}`" if info["usuario"] else ""))
          st.code(info["secreto"], language=None)
          if st.button("🗑️ Eliminar", key=f"del_{serv}"):
            del boveda[serv]
            cifrado = cifrador.encrypt(json.dumps(boveda).encode()).decode()
            set_cookie("boveda_claves_pau", cifrado, duration_days=365)
            st.rerun()
