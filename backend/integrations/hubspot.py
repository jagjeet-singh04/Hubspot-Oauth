import os
import json
import secrets
import asyncio
from fastapi import Request, HTTPException
from fastapi.responses import HTMLResponse
import httpx
import requests
import base64

from integrations.integration_item import IntegrationItem
from redis_client import add_key_value_redis, get_value_redis, delete_key_redis

# Read client credentials from environment variables for safety
def _hubspot_config():
    client_id = os.environ.get('HUBSPOT_CLIENT_ID') or 'XXX'
    client_secret = os.environ.get('HUBSPOT_CLIENT_SECRET') or 'XXX'
    scope = os.environ.get('HUBSPOT_SCOPES') or 'crm.objects.contacts.read'
    redirect_uri = os.environ.get('HUBSPOT_REDIRECT_URI') or 'http://localhost:8000/integrations/hubspot/oauth2callback'
    auth_url = (
        f'https://app.hubspot.com/oauth/authorize?client_id={client_id}'
        f'&redirect_uri={requests.utils.quote(redirect_uri, safe="")}'
        f'&scope={requests.utils.quote(scope, safe="")}'
        f'&response_type=code'
    )
    return client_id, client_secret, scope, redirect_uri, auth_url


def hubspot_config_debug():
    client_id, client_secret, scope, redirect_uri, auth_url = _hubspot_config()
    return {
        'has_client_id': bool(client_id and client_id != 'XXX'),
        'has_client_secret': bool(client_secret and client_secret != 'XXX'),
        'redirect_uri': redirect_uri,
        'scope': scope,
        'authorization_url_example': f'{auth_url}&state=example_state',
    }


async def authorize_hubspot(user_id, org_id):
    CLIENT_ID, CLIENT_SECRET, SCOPE, REDIRECT_URI, AUTHORIZATION_URL = _hubspot_config()
    if CLIENT_ID == 'XXX' or CLIENT_SECRET == 'XXX':
        raise HTTPException(status_code=400, detail='HubSpot client credentials are not configured. Set HUBSPOT_CLIENT_ID and HUBSPOT_CLIENT_SECRET, then restart the backend.')

    state_data = {
        'state': secrets.token_urlsafe(32),
        'user_id': user_id,
        'org_id': org_id,
    }
    # Save original JSON to redis; send URL-safe base64 in the query param
    await add_key_value_redis(
        f'hubspot_state:{org_id}:{user_id}', json.dumps(state_data), expire=600
    )
    encoded_state = base64.urlsafe_b64encode(
        json.dumps(state_data).encode('utf-8')
    ).decode('utf-8')

    return f'{AUTHORIZATION_URL}&state={encoded_state}'


async def oauth2callback_hubspot(request: Request):
    CLIENT_ID, CLIENT_SECRET, SCOPE, REDIRECT_URI, _ = _hubspot_config()
    if request.query_params.get('error'):
        # HubSpot may return "access_denied" etc.
        raise HTTPException(status_code=400, detail=request.query_params.get('error'))

    code = request.query_params.get('code')
    encoded_state = request.query_params.get('state')
    if not code or not encoded_state:
        raise HTTPException(status_code=400, detail='Missing code or state in callback.')

    try:
        state_data = json.loads(base64.urlsafe_b64decode(encoded_state).decode('utf-8'))
    except Exception:
        raise HTTPException(status_code=400, detail='Invalid state format.')

    original_state = state_data.get('state')
    user_id = state_data.get('user_id')
    org_id = state_data.get('org_id')

    saved_state = await get_value_redis(f'hubspot_state:{org_id}:{user_id}')
    if not saved_state or original_state != json.loads(saved_state).get('state'):
        raise HTTPException(status_code=400, detail='State does not match.')

    # Exchange authorization code for tokens
    async with httpx.AsyncClient() as client:
        token_response, _ = await asyncio.gather(
            client.post(
                'https://api.hubapi.com/oauth/v1/token',
                data={
                    'grant_type': 'authorization_code',
                    'client_id': CLIENT_ID,
                    'client_secret': CLIENT_SECRET,
                    'redirect_uri': REDIRECT_URI,
                    'code': code,
                },
                headers={'Content-Type': 'application/x-www-form-urlencoded'},
            ),
            delete_key_redis(f'hubspot_state:{org_id}:{user_id}'),
        )

    if token_response.status_code != 200:
        try:
            detail = token_response.json()
        except Exception:
            detail = token_response.text
        raise HTTPException(status_code=400, detail=f'Failed to exchange token: {detail}')

    await add_key_value_redis(
        f'hubspot_credentials:{org_id}:{user_id}', json.dumps(token_response.json()), expire=600
    )

    close_window_script = """
    <html>
        <script>
            window.close();
        </script>
    </html>
    """
    return HTMLResponse(content=close_window_script)


async def get_hubspot_credentials(user_id, org_id):
    credentials = await get_value_redis(f'hubspot_credentials:{org_id}:{user_id}')
    if not credentials:
        raise HTTPException(status_code=400, detail='No credentials found.')
    credentials = json.loads(credentials)
    await delete_key_redis(f'hubspot_credentials:{org_id}:{user_id}')
    return credentials


def create_integration_item_metadata_object(contact: dict) -> IntegrationItem:
    props = contact.get('properties', {}) or {}
    first = props.get('firstname') or ''
    last = props.get('lastname') or ''
    email = props.get('email') or ''
    name = (first + ' ' + last).strip() or email or f"Contact {contact.get('id')}"

    return IntegrationItem(
        id=str(contact.get('id')),
        type='Contact',
        name=name,
        creation_time=props.get('createdate'),
        last_modified_time=props.get('hs_lastmodifieddate'),
        url=f"https://app.hubspot.com/contacts/{contact.get('id')}",
        parent_id=None,
        parent_path_or_name=None,
    )


async def get_items_hubspot(credentials):
    """Fetch a sample of HubSpot contacts and return as IntegrationItem list."""
    try:
        credentials = json.loads(credentials)
    except Exception:
        # Might already be a dict
        pass

    access_token = credentials.get('access_token') if isinstance(credentials, dict) else None
    if not access_token:
        raise HTTPException(status_code=400, detail='Missing access token in credentials.')

    url = (
        'https://api.hubapi.com/crm/v3/objects/contacts'
        '?limit=20&properties=firstname,lastname,email,createdate,hs_lastmodifieddate'
    )
    headers = {'Authorization': f'Bearer {access_token}'}
    response = requests.get(url, headers=headers)

    if response.status_code != 200:
        try:
            detail = response.json()
        except Exception:
            detail = response.text
        raise HTTPException(status_code=400, detail=f'Failed to fetch contacts: {detail}')

    results = response.json().get('results', [])
    items: list[IntegrationItem] = []
    for contact in results:
        items.append(create_integration_item_metadata_object(contact))

    print(f'HubSpot items: {items}')
    return items