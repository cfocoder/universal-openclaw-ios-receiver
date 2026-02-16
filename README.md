# Universal OpenClaw iOS Receiver 🍎🔗

A lightweight, universal bridge built with **FastAPI** designed to receive any data from an iPhone (via **iOS Shortcuts**) and forward it to automation systems like **OpenClaw**, **n8n**, or custom databases.

## 🚀 Purpose

iPhones are powerful sensors, but sending their data to personal servers can be cumbersome. This receiver simplifies the process:
1. Receives a generic JSON from iOS.
2. Validates security via an API Key.
3. Processes and forwards data in the background (Background Tasks) so the iOS Shortcut completes instantly.

## 🛠️ Features

- **Universal**: Not tied to a single data type. Send location, health metrics, photos (as Base64), battery levels, and more.
- **Secure**: Requires an `X-API-Key` header to process any request.
- **Async Performance**: Built with FastAPI for high performance and non-blocking forwarding.
- **Docker Ready**: Ready to deploy on **Coolify**, Portainer, or any Docker environment.

## 📦 Installation with Coolify

1. Create a new **Project** in your Coolify instance.
2. Select **Public Repository** and point to your fork of this repo.
3. In **Environment Variables**, configure:
   - `BRIDGE_API_KEY`: Your secret key.
   - `N8N_WEBHOOK_URL`: (Optional) Your n8n endpoint.
   - `OPENCLAW_API_URL`: (Optional) Your OpenClaw API endpoint.
4. Coolify will detect the `Dockerfile` and deploy the service on port 8000.

## 📱 iOS Configuration (Shortcuts)

To send data (e.g., Location when CarPlay connects):
1. Create a new **Shortcut**.
2. Add the **Get Current Location** action.
3. Add a **Dictionary** action and build your JSON:
   - `type`: "location"
   - `data`: (Add latitude, longitude, speed, etc.)
4. Add the **Get Contents of URL** action:
   - URL: `https://your-server.com/ingest`
   - Method: **POST**
   - Headers: Add `X-API-Key` with your secret key.
   - Request Body: Select the Dictionary created.

## 📄 License

MIT - Feel free to use, improve, and share.
