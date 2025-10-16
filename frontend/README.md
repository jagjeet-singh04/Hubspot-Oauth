# VectorShift Integrations Assessment – Frontend

This React app is the UI for testing integrations. HubSpot has been added alongside Airtable and Notion.

## Prerequisites

- Node 16+ for the frontend
- Python 3.10+ for the backend
- Redis running locally on port 6379
- A HubSpot app with OAuth enabled

## Configure HubSpot OAuth

On the backend, set these environment variables before starting the server:

- HUBSPOT_CLIENT_ID
- HUBSPOT_CLIENT_SECRET
- HUBSPOT_REDIRECT_URI (optional; defaults to http://localhost:8000/integrations/hubspot/oauth2callback)
- HUBSPOT_SCOPES (optional; default: `crm.objects.contacts.read`)

In your HubSpot app settings, set the redirect URL to match the backend route above.

## Run the project

1. Start Redis
2. Backend (from `backend/`):
	- Install Python deps (first time): `pip install -r requirements.txt`
	- Start server: `uvicorn main:app --reload`
3. Frontend (from `frontend/`):
	- Install deps (first time): `npm i`
	- Start app: `npm run start`

Open http://localhost:3000 and select an integration. For HubSpot, click Connect to HubSpot and complete OAuth; then click Load Data to fetch contacts.

Loaded data is printed to the browser console and echoed in the UI.

