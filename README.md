# AI-Powered Chatbot

A Flask web app where users chat with an AI assistant. Conversations and
messages are persisted to SQLite, chat history is searchable, and the app
uses multi-turn context so the AI remembers the conversation.

**Stack:** Flask, SQLite, OpenAI API, vanilla JS/CSS, deployed on AWS EC2
with Gunicorn + Nginx.

## Features
- Multi-turn chat with conversation memory
- Persistent chat history (SQLite)
- Full-text search across all past conversations
- Clean sidebar UI with conversation list
- Health check endpoint for load balancers / uptime monitors

---

## 1. Run it locally

```bash
# Clone / cd into the project
cd ai-chatbot

# Create a virtual environment
python3 -m venv venv
source venv/bin/activate      # Windows: venv\Scripts\activate

# Install dependencies
pip install -r requirements.txt

# Configure your API key
cp .env.example .env
# then edit .env and paste your OpenAI key

# Load env vars and run
export $(cat .env | xargs)    # Windows: use `set` per line instead
python app.py
```

Open **http://localhost:5000** in your browser.

> No API key yet? The app still runs in "demo mode" and replies with a
> placeholder message instead of crashing — useful for testing the UI/DB
> before you have a key.

### Getting an OpenAI API key
Sign up at https://platform.openai.com/api-keys and create a key. Free-tier
usage is limited — for a resume demo, a few dollars of credit goes a long way.
(Prefer Gemini instead? Swap the `openai` client in `app.py` for
`google-generativeai`; the rest of the app — routes, DB, frontend — stays
the same.)

---

## 2. Push it to GitHub

```bash
cd ai-chatbot
git init
git add .
git commit -m "Initial commit: AI chatbot with Flask + SQLite"

# Create a new repo on github.com first, then:
git branch -M main
git remote add origin https://github.com/<your-username>/ai-chatbot.git
git push -u origin main
```

Your `.env` and `chatbot.db` are already excluded via `.gitignore`, so you
won't leak your API key.

---

## 3. Deploy to AWS EC2 (for your resume/cloud project)

This gives you real, demonstrable AWS experience: EC2, security groups,
SSH key management, a Linux production server, and process management with
Gunicorn + Nginx.

### Step 1 — Launch an EC2 instance
1. AWS Console → EC2 → **Launch Instance**
2. Name: `ai-chatbot-server`
3. AMI: **Ubuntu Server 22.04 LTS** (free tier eligible)
4. Instance type: `t2.micro` (free tier)
5. Key pair: create a new one, download the `.pem` file
6. Network settings → **Allow SSH (22)**, **Allow HTTP (80)** from anywhere
7. Launch

### Step 2 — Connect
```bash
chmod 400 your-key.pem
ssh -i your-key.pem ubuntu@<EC2_PUBLIC_IP>
```

### Step 3 — Install dependencies on the server
```bash
sudo apt update && sudo apt upgrade -y
sudo apt install -y python3-pip python3-venv nginx git
```

### Step 4 — Get your code onto the server
```bash
git clone https://github.com/<your-username>/ai-chatbot.git
cd ai-chatbot
python3 -m venv venv
source venv/bin/activate
pip install -r requirements.txt
```

Create the `.env` file on the server (never commit real keys to Git):
```bash
nano .env
# paste OPENAI_API_KEY=sk-...  then save (Ctrl+O, Enter, Ctrl+X)
```

### Step 5 — Run with Gunicorn as a systemd service
Create `/etc/systemd/system/chatbot.service`:
```ini
[Unit]
Description=Gunicorn instance for AI Chatbot
After=network.target

[Service]
User=ubuntu
WorkingDirectory=/home/ubuntu/ai-chatbot
EnvironmentFile=/home/ubuntu/ai-chatbot/.env
ExecStart=/home/ubuntu/ai-chatbot/venv/bin/gunicorn -w 3 -b 127.0.0.1:8000 app:app
Restart=always

[Install]
WantedBy=multi-user.target
```

```bash
sudo systemctl daemon-reload
sudo systemctl enable chatbot
sudo systemctl start chatbot
sudo systemctl status chatbot   # should show "active (running)"
```

### Step 6 — Reverse proxy with Nginx
Edit `/etc/nginx/sites-available/default`, replace the `location /` block with:
```nginx
location / {
    proxy_pass http://127.0.0.1:8000;
    proxy_set_header Host $host;
    proxy_set_header X-Real-IP $remote_addr;
}
```
```bash
sudo nginx -t
sudo systemctl restart nginx
```

Visit `http://<EC2_PUBLIC_IP>` — your chatbot is now live on AWS.

### Optional resume-boosting upgrades
- Point a domain name at it via Route 53 + free HTTPS via Let's Encrypt (`certbot`)
- Swap SQLite for **AWS RDS (PostgreSQL)** for a "real" managed database
- Store the API key in **AWS Secrets Manager** instead of a `.env` file
- Add a **CloudWatch** alarm on the EC2 instance for uptime monitoring
- Put it behind an **Application Load Balancer** + Auto Scaling Group to talk about scalability in interviews

---

## Resume bullet you can use
> Built and deployed a full-stack AI chatbot (Flask, SQLite, OpenAI API) with
> multi-turn conversation memory and searchable chat history; deployed to
> production on AWS EC2 using Gunicorn and Nginx as a reverse proxy.
