import base64
import json
import os
import re
import time
from difflib import SequenceMatcher
import requests
from flask import Flask, render_template, request, jsonify
from google.auth.transport.requests import Request
from google.oauth2.credentials import Credentials
from google_auth_oauthlib.flow import InstalledAppFlow
from googleapiclient.discovery import build

MON_COMPTE_INSTA = ""
SCOPES = ['https://www.googleapis.com/auth/contacts']
MAPPING_FILE = 'mappings.json'
FOLLOWING_CACHE_FILE = 'following_cache.json'
FOLLOWING_HTML_FILE = 'following.html'
COOKIES_FILE = 'insta_cookies.json'

app = Flask(__name__, template_folder='.')

def get_google_service():
    creds = None
    if os.path.exists('token.json'):
        creds = Credentials.from_authorized_user_file('token.json', SCOPES)
    if not creds or not creds.valid:
        if creds and creds.expired and creds.refresh_token:
            creds.refresh(Request())
        else:
            flow = InstalledAppFlow.from_client_secrets_file('credentials.json', SCOPES)
            creds = flow.run_local_server(port=0)
        with open('token.json', 'w') as token:
            token.write(creds.to_json())
    return build('people', 'v1', credentials=creds)

def get_insta_session():
    session = requests.Session()
    cookies = {}
    if os.path.exists(COOKIES_FILE):
        with open(COOKIES_FILE, 'r', encoding='utf-8') as f:
            cookies = json.load(f)
            session.cookies.update(cookies)
    session.headers.update({
        'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64; rv:132.0) Gecko/20100101 Firefox/132.0',
        'X-IG-App-ID': '936619743392459',
        'X-CSRFToken': cookies.get('csrftoken', ''),
        'X-Requested-With': 'XMLHttpRequest',
        'Referer': 'https://www.instagram.com/'
    })
    return session

def load_mappings():
    if os.path.exists(MAPPING_FILE):
        with open(MAPPING_FILE, 'r', encoding='utf-8') as f:
            return json.load(f)
    return {}

def save_mappings(data):
    with open(MAPPING_FILE, 'w', encoding='utf-8') as f:
        json.dump(data, f, ensure_ascii=False, indent=2)

def get_google_contacts(service):
    results = service.people().connections().list(
        resourceName='people/me',
        pageSize=1000,
        personFields='names,urls,imClients'
    ).execute()
    contacts = []
    for p in results.get('connections', []):
        names = p.get('names', [])
        if not names:
            continue
        display_name = names[0].get('displayName', '')
        existing_insta = ""
        for url_obj in p.get('urls', []):
            m = re.search(r'instagram\.com/([a-zA-Z0-9._]+)', url_obj.get('value', ''))
            if m:
                existing_insta = m.group(1)
        for im in p.get('imClients', []):
            if im.get('protocol', '').lower() == 'instagram':
                existing_insta = im.get('username', '').lstrip('@')

        contacts.append({
            'id': p['resourceName'],
            'name': display_name,
            'existing_insta': existing_insta
        })
    return sorted(contacts, key=lambda x: x['name'].lower())

def get_insta_following():
    if os.path.exists(FOLLOWING_CACHE_FILE):
        with open(FOLLOWING_CACHE_FILE, 'r', encoding='utf-8') as f:
            return json.load(f)
    if os.path.exists(FOLLOWING_HTML_FILE):
        with open(FOLLOWING_HTML_FILE, 'r', encoding='utf-8') as f:
            html = f.read()
        ignored = {'explore', 'accounts', 'about', 'legal', 'privacy', 'terms', 'developer'}
        users = sorted(set(re.findall(r'instagram\.com/(?:_u/)?([a-zA-Z0-9._]+)', html)))
        following = [{'username': u, 'full_name': '', 'bio': ''} for u in users if u not in ignored]
        with open(FOLLOWING_CACHE_FILE, 'w', encoding='utf-8') as f:
            json.dump(following, f, ensure_ascii=False, indent=2)
        return following
    return []

def suggest_match(contact_name, following_list):
    best_user, best_score = "", 0.0
    c_lower = contact_name.lower()
    for f in following_list:
        s1 = SequenceMatcher(None, c_lower, f.get('full_name', '').lower()).ratio() if f.get('full_name') else 0
        s2 = SequenceMatcher(None, c_lower.replace(" ", ""), f['username'].lower()).ratio()
        score = max(s1, s2)
        if score > best_score and score >= 0.65:
            best_score, best_user = score, f['username']
    return best_user

@app.route('/')
def index():
    service = get_google_service()
    contacts = get_google_contacts(service)
    following = get_insta_following()
    saved = load_mappings()
    used_usernames = {v['username'].lower() for v in saved.values()}

    for f in following:
        f['used'] = f['username'].lower() in used_usernames

    for c in contacts:
        cid = c['id']
        if cid in saved:
            c['assigned'], c['suggested'] = saved[cid]['username'], ""
        elif c['existing_insta']:
            c['assigned'], c['suggested'] = c['existing_insta'], ""
        else:
            c['assigned'], c['suggested'] = "", suggest_match(c['name'], following)
    return render_template('index.html', contacts=contacts, following=following)

@app.route('/save', methods=['POST'])
def save():
    data = request.json
    save_mappings(data)
    return jsonify({"message": f"{len(data)} associations enregistrées dans mappings.json !"})

@app.route('/enrich_following', methods=['POST'])
def enrich_following():
    following = get_insta_following()
    session = get_insta_session()
    updated = 0
    for idx, f in enumerate(following, 1):
        if f.get('full_name'):
            continue
        username = f['username']
        try:
            r = session.get(f"https://www.instagram.com/api/v1/users/web_profile_info/?username={username}", timeout=10)
            if r.status_code == 200 and r.text.strip().startswith('{'):
                user_data = r.json()['data']['user']
                f['full_name'] = user_data.get('full_name', '') or username
                f['bio'] = (user_data.get('biography', '') or '').replace('\n', ' ')[:60]
                updated += 1
                print(f"[{idx}/{len(following)}] Enrichi : @{username} -> {f['full_name']}", flush=True)
            else:
                print(f"[{idx}/{len(following)}] Limite atteinte (HTTP {r.status_code}), sauvegarde du progrès...", flush=True)
                break
            with open(FOLLOWING_CACHE_FILE, 'w', encoding='utf-8') as out:
                json.dump(following, out, ensure_ascii=False, indent=2)
            time.sleep(2)
        except Exception as e:
            print(f"[{idx}/{len(following)}] Arrêt temporaire ({e})", flush=True)
            break
    return jsonify({"message": f"{updated} profils enrichis (nom complet + bio) !"})

@app.route('/sync', methods=['POST'])
def sync():
    mappings = load_mappings()
    service = get_google_service()
    session = get_insta_session()
    logs = []
    total = len(mappings)

    for idx, (res_id, info) in enumerate(mappings.items(), 1):
        name, username = info['name'], info['username']
        try:
            pic_url = None
            r = session.get(f"https://www.instagram.com/api/v1/users/web_profile_info/?username={username}", timeout=10)
            if r.status_code == 200 and r.text.strip().startswith('{'):
                pic_url = r.json()['data']['user']['profile_pic_url_hd']
            else:
                r_html = requests.get(
                    f"https://www.instagram.com/{username}/",
                    headers={'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36'},
                    timeout=10
                )
                m = re.search(r'<meta property="og:image" content="([^"]+)"', r_html.text)
                if m:
                    pic_url = m.group(1).replace('&amp;', '&')
                else:
                    raise Exception(f"Bloqué par Instagram (HTTP {r.status_code})")

            img_data = requests.get(pic_url, timeout=10).content
            encoded_img = base64.b64encode(img_data).decode('utf-8')

            service.people().updateContactPhoto(
                resourceName=res_id,
                body={'photoBytes': encoded_img}
            ).execute()

            person = service.people().get(
                resourceName=res_id,
                personFields='imClients,urls,metadata'
            ).execute()

            im_clients = person.get('imClients', [])
            urls = person.get('urls', [])
            insta_url = f"https://www.instagram.com/{username}/"

            if not any(im.get('protocol', '').lower() == 'instagram' and im.get('username', '').lstrip('@').lower() == username.lower() for im in im_clients):
                im_clients.append({'protocol': 'Instagram', 'username': username})

            if not any(username.lower() in u.get('value', '').lower() and 'instagram.com' in u.get('value', '').lower() for u in urls):
                urls.append({'value': insta_url, 'type': 'Instagram'})

            service.people().updateContact(
                resourceName=res_id,
                updatePersonFields='imClients,urls',
                body={
                    'etag': person['etag'],
                    'imClients': im_clients,
                    'urls': urls
                }
            ).execute()

            msg = f"[{idx}/{total}] [OK] {name} -> @{username} (photo + champ Instagram)"
        except Exception as e:
            msg = f"[{idx}/{total}] [ERREUR] {name} (@{username}) : {e}"

        print(msg, flush=True)
        logs.append(msg)
        time.sleep(3)

    return jsonify({"logs": "\n".join(logs)})

if __name__ == '__main__':
    print("Interface prête : http://127.0.0.1:5000")
    app.run(debug=False, port=5000)