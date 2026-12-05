import urllib.parse
import instaloader

USERNAME = "jamichdr"

COOKIES = {
    "sessionid": urllib.parse.unquote("180497495%3AEz53IoHlVwvBo2%3A17%3AAYmNIeWASSWynA9mrRw-LAm_s0XQ_jOOrJseWEwcKQ"),
    "csrftoken": "ql_SzJO6s52GeQX4k7xwfa",
    "ds_user_id": "180497495",
    "mid": "avt16QALAAHV04Yb5bpl80dNvTLL",
}

L = instaloader.Instaloader()
L.context._session.cookies.update(COOKIES)
L.context.username = USERNAME
L.save_session_to_file(filename=f"session-{USERNAME}")
print("Session sauvegardée avec succès !")