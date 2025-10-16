# VectorShift Integrations Assessment – Backend

FastAPI backend exposing OAuth flows and data loaders for Airtable, Notion, and HubSpot.

## Prerequisites

- Python 3.10+
- HubSpot app with OAuth enabled (Client ID/Secret)
- Redis running on localhost:6379 (recommended). If you don't have Redis, set `USE_IN_MEMORY_STORE=true` to use an in-memory fallback (not persistent, single-process only).

## Setup

1. Install dependencies:
   - pip install -r requirements.txt
2. Create a `.env` file (see `.env.example`) and set your HubSpot OAuth credentials.
3. Start Redis (separate terminal):
   - redis-server
4. Run the server:
   - uvicorn main:app --reload

## Environment variables

- HUBSPOT_CLIENT_ID
- HUBSPOT_CLIENT_SECRET
- HUBSPOT_REDIRECT_URI (default: http://localhost:8000/integrations/hubspot/oauth2callback)
- HUBSPOT_SCOPES (default: crm.objects.contacts.read)
- REDIS_HOST (optional; default: localhost)
 - USE_IN_MEMORY_STORE (optional; set to `true` to avoid installing Redis; data is ephemeral)

## HubSpot endpoints

- POST /integrations/hubspot/authorize
- GET  /integrations/hubspot/oauth2callback
- POST /integrations/hubspot/credentials
- POST /integrations/hubspot/get_hubspot_items

The frontend handles the OAuth popup and polling for credentials.
