# 🔍 LinkLens

**A self-hosted URL shortener with a live click-analytics dashboard, deployed with Docker Compose on AWS EC2 and automated by Jenkins.**

![Python](https://img.shields.io/badge/Python-3.11-3776AB?logo=python&logoColor=white)
![Docker](https://img.shields.io/badge/Docker-Compose-2496ED?logo=docker&logoColor=white)
![Jenkins](https://img.shields.io/badge/Jenkins-CI%2FCD-D24939?logo=jenkins&logoColor=white)
![AWS](https://img.shields.io/badge/AWS-EC2-FF9900?logo=amazonaws&logoColor=white)
![License](https://img.shields.io/badge/License-MIT-green)

## 📸 Live Demo Proof

<table>
  <tr>
    <td width="50%"><img src="screenshots/01-landing.png" alt="Landing page"><br><sub><b>Landing + login/register</b></sub></td>
    <td width="50%"><img src="screenshots/02-dashboard-links.png" alt="Dashboard"><br><sub><b>Dashboard: my links</b></sub></td>
  </tr>
  <tr>
    <td width="50%"><img src="screenshots/03-create-link.png" alt="Create link"><br><sub><b>Creating a short link</b></sub></td>
    <td width="50%"><img src="screenshots/04-analytics-charts.png" alt="Analytics"><br><sub><b>Per-link analytics charts</b></sub></td>
  </tr>
  <tr>
    <td width="50%"><img src="screenshots/05-qr-code.png" alt="QR code"><br><sub><b>Generated QR code</b></sub></td>
    <td width="50%"><img src="screenshots/06-swagger-api.png" alt="Swagger"><br><sub><b>Swagger UI at /api/docs</b></sub></td>
  </tr>
  <tr>
    <td width="50%"><img src="screenshots/07-jenkins-pipeline.png" alt="Jenkins"><br><sub><b>Jenkins pipeline, all stages green</b></sub></td>
    <td width="50%"></td>
  </tr>
</table>

> **Before publishing screenshots:** blur public IP addresses, JWT tokens and your AWS account ID.

## 🏗️ Architecture

```
                         ┌──────────────────────────────────────────┐
                         │            AWS EC2 (Ubuntu 22.04)        │
                         │                                          │
 Public user             │   ┌─────────┐  /r/<slug>   ┌──────────┐  │
 clicks short URL ──────────►│         │─────────────►│  Flask   │  │
                         │   │  Nginx  │  /stats/*    │ (Gunicorn)│ │
 Dashboard user ────────────►│  :80    │─────────────►│  :5000   │  │
 (browser, JWT)          │   │         │  /api/*      └────┬─────┘  │
                         │   │ static  │                   │        │
                         │   │ frontend│            ┌──────▼─────┐  │
                         │   └─────────┘            │ PostgreSQL │  │
                         │                          │  16 (pgdata)│ │
                         │   ┌──────────────┐       └────────────┘  │
 Git push ──► Jenkins :8080 ─► docker compose build + up            │
                         │   └──────────────┘                       │
                         └──────────────────────────────────────────┘

 Click flow:  GET /r/<slug> → record click (referrer, browser, OS, device, country) → 302 → original URL
```

## ✨ Features

**Public (no auth)**
- `/r/<slug>` redirects (302) to the original URL and records a click
- Each click stores timestamp, referrer, browser + OS (parsed with `user-agents`) and approximate country (GeoIP, falls back to `Unknown`)
- Public stats page `/stats/<slug>` with total clicks and a 7-day chart, shareable without login
- Expired links return `410 Gone`

**Authenticated (JWT)**
- Register / login
- Create short links with a long URL, optional custom slug and optional expiry
- Dashboard with short URL, original URL, total clicks, created date, copy button and QR download
- Per-link analytics: 30-day line chart, top 5 referrers (bar), device breakdown (doughnut), top 5 countries (table)
- Delete links, download a server-generated QR code PNG

## 🧰 Tech Stack

| Layer | Technology |
|---|---|
| Backend | Python 3.11, Flask, Flask-SQLAlchemy, Flask-JWT-Extended, flask-restx (Swagger) |
| Utilities | qrcode[pil], user-agents, geoip2, psycopg2-binary, Gunicorn |
| Frontend | HTML5, Tailwind CSS (CDN), vanilla JavaScript, Chart.js (CDN) |
| Database | PostgreSQL 16 |
| Proxy | Nginx |
| Containers | Docker + Docker Compose (3 services) |
| CI/CD | Jenkins (declarative pipeline) |
| Cloud | AWS EC2, Ubuntu 22.04 |

## 🔌 API Endpoints

| Method | Endpoint | Auth | Description |
|---|---|---|---|
| POST | `/api/auth/register` | No | Create user |
| POST | `/api/auth/login` | No | Return JWT |
| POST | `/api/links` | Yes | Create short link (`url`, `custom_slug?`, `expires_at?`) |
| GET | `/api/links` | Yes | List my links + click counts |
| GET | `/api/links/<slug>/analytics` | Yes | Aggregated analytics |
| DELETE | `/api/links/<slug>` | Yes | Delete link |
| GET | `/api/links/<slug>/qrcode` | Yes | PNG QR code |
| GET | `/r/<slug>` | No | Redirect + record click |
| GET | `/stats/<slug>` | No | Public stats page (HTML) |
| GET | `/api/health` | No | Health check |
| GET | `/api/docs` | No | Swagger UI |

Errors are JSON: `400`, `401`, `404`, `410`, `500` (plus `409` for duplicate email or slug).

## 💻 Run Locally

```bash
git clone https://github.com/<your-username>/linklens.git
cd linklens
cp .env.example .env        # set DB_PASSWORD and JWT_SECRET (32+ chars)
docker compose up --build
```

Open <http://localhost>. Swagger is at <http://localhost/api/docs>.

Run the tests without Docker Compose:

```bash
cd backend && pip install -r requirements.txt && python -m pytest -q
```

## ☁️ Deploy to AWS EC2

**1. Launch the instance.** Ubuntu Server 22.04 LTS, `t3.small` recommended. For `t2.micro` (free tier) add swap after logging in:

```bash
sudo fallocate -l 2G /swapfile && sudo chmod 600 /swapfile
sudo mkswap /swapfile && sudo swapon /swapfile
echo '/swapfile none swap sw 0 0' | sudo tee -a /etc/fstab
```

**2. Security group (inbound).**

| Port | Source | Purpose |
|---|---|---|
| 22 | Your IP only | SSH |
| 80 | 0.0.0.0/0 | LinkLens (HTTP) |
| 8080 | Your IP only (recommended) | Jenkins UI |

**3. Install Docker, Compose, Java and Jenkins.**

```bash
ssh -i your-key.pem ubuntu@<ec2-ip>

# Docker + Compose plugin
sudo apt-get update && sudo apt-get install -y ca-certificates curl gnupg git
sudo install -m 0755 -d /etc/apt/keyrings
curl -fsSL https://download.docker.com/linux/ubuntu/gpg | sudo gpg --dearmor -o /etc/apt/keyrings/docker.gpg
sudo chmod a+r /etc/apt/keyrings/docker.gpg
echo "deb [arch=$(dpkg --print-architecture) signed-by=/etc/apt/keyrings/docker.gpg] https://download.docker.com/linux/ubuntu $(. /etc/os-release && echo $VERSION_CODENAME) stable" | sudo tee /etc/apt/sources.list.d/docker.list
sudo apt-get update
sudo apt-get install -y docker-ce docker-ce-cli containerd.io docker-buildx-plugin docker-compose-plugin
sudo usermod -aG docker ubuntu

# Jenkins (needs Java 17)
sudo apt-get install -y fontconfig openjdk-17-jre
sudo wget -O /usr/share/keyrings/jenkins-keyring.asc https://pkg.jenkins.io/debian-stable/jenkins.io-2023.key
echo "deb [signed-by=/usr/share/keyrings/jenkins-keyring.asc] https://pkg.jenkins.io/debian-stable binary/" | sudo tee /etc/apt/sources.list.d/jenkins.list
sudo apt-get update && sudo apt-get install -y jenkins
```

**4. Let Jenkins use Docker.**

```bash
sudo usermod -aG docker jenkins
sudo systemctl restart jenkins
sudo cat /var/lib/jenkins/secrets/initialAdminPassword   # unlock Jenkins at http://<ec2-ip>:8080
```

**5. Prepare the environment file.**

```bash
git clone https://github.com/<your-username>/linklens.git
cd linklens
cp .env.example .env
nano .env     # DB_PASSWORD, JWT_SECRET (openssl rand -hex 32), BASE_URL=http://<your-ec2-ip>
```

**6. Create the Jenkins job.**
1. Install suggested plugins, create an admin user.
2. **Manage Jenkins → Credentials → Global → Add Credentials** → kind **Secret file**, upload the `.env` from step 5, ID **`linklens-env`**.
3. **New Item → Pipeline** → *Pipeline script from SCM* → SCM **Git** → your repo URL → Script Path `Jenkinsfile`.

**7. Build Now.** When the pipeline is green, visit `http://<ec2-ip>`.

> Deploy through **either** the manual `docker compose up` **or** Jenkins, not both at once. They share the project name `linklens`.

## 🔁 Jenkins Pipeline Stages

| # | Stage | What it does |
|---|---|---|
| 1 | Checkout | `checkout scm`, loads `.env` from the secret-file credential |
| 2 | Lint & Test | Builds the backend image, runs flake8 (syntax/pyflakes) and pytest |
| 3 | Build | `docker compose build` |
| 4 | Deploy | `docker compose down || true` then `docker compose up -d` |
| 5 | Health Check | Waits, then `curl -f http://localhost/api/health` |
| 6 | Smoke Test | Registers a user, creates a link, verifies `/r/<slug>` returns 302, cleans up |

## 📁 Project Structure

```
linklens/
├── backend/
│   ├── app.py
│   ├── config.py
│   ├── models.py
│   ├── utils.py
│   ├── routes/
│   │   ├── auth.py
│   │   ├── links.py
│   │   └── redirect.py
│   ├── tests/test_health.py
│   ├── requirements.txt
│   └── Dockerfile
├── frontend/
│   ├── index.html
│   ├── dashboard.html
│   ├── analytics.html
│   ├── css/style.css
│   ├── js/{auth,dashboard,analytics,api}.js
│   └── Dockerfile
├── nginx/nginx.conf
├── screenshots/
├── geoip/
├── docker-compose.yml
├── Jenkinsfile
├── .env.example
├── .gitignore
├── .dockerignore
└── README.md
```

## 🎓 What I Learned

- Designing a Flask app factory with blueprints and a Swagger-documented REST API
- Stateless JWT authentication and why the identity claim should be a string
- Recording analytics inside a redirect without ever blocking or breaking the redirect
- Aggregating time-series data in SQL and zero-filling missing days
- Running Gunicorn with `--preload` and disposing DB connections before workers fork
- Orchestrating multi-container apps with health-checked dependencies in Docker Compose
- Building a declarative Jenkins pipeline with secret-file credentials and a real smoke test
- Provisioning and securing an EC2 instance (security groups, swap on small instances)

## 🌍 GeoIP (optional)

The project runs with no GeoIP database: country resolves to `Unknown`. To enable it, download **GeoLite2-Country.mmdb** from MaxMind (free account), place it at `geoip/GeoLite2-Country.mmdb`, and run `docker compose restart backend`. The file is git-ignored because MaxMind's license forbids redistribution.

## ⚠️ Limitations

- **Single node**: one EC2 instance, no high availability or horizontal scaling
- **No HTTPS**: HTTP only; put it behind a domain with TLS (e.g. Let's Encrypt) for real use
- **Approximate country detection**: IP-based GeoIP, inaccurate for VPNs/proxies, and `Unknown` without a GeoLite2 DB
- **No rate limiting**: acknowledged but not implemented, so the API is open to abuse
- Expiry times are interpreted as UTC

## 📄 License

MIT. See below.

```
MIT License

Copyright (c) 2026 <Your Name>

Permission is hereby granted, free of charge, to any person obtaining a copy
of this software and associated documentation files (the "Software"), to deal
in the Software without restriction, including without limitation the rights
to use, copy, modify, merge, publish, distribute, sublicense, and/or sell
copies of the Software, and to permit persons to whom the Software is
furnished to do so, subject to the following conditions:

The above copyright notice and this permission notice shall be included in all
copies or substantial portions of the Software.

THE SOFTWARE IS PROVIDED "AS IS", WITHOUT WARRANTY OF ANY KIND, EXPRESS OR
IMPLIED, INCLUDING BUT NOT LIMITED TO THE WARRANTIES OF MERCHANTABILITY,
FITNESS FOR A PARTICULAR PURPOSE AND NONINFRINGEMENT. IN NO EVENT SHALL THE
AUTHORS OR COPYRIGHT HOLDERS BE LIABLE FOR ANY CLAIM, DAMAGES OR OTHER
LIABILITY, WHETHER IN AN ACTION OF CONTRACT, TORT OR OTHERWISE, ARISING FROM,
OUT OF OR IN CONNECTION WITH THE SOFTWARE OR THE USE OR OTHER DEALINGS IN THE
SOFTWARE.
```
