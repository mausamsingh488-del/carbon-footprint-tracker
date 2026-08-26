# 🌍 Carbon Footprint Tracker

A full-stack Flask web application for tracking, visualizing, and reducing your personal carbon footprint — with a quick calculator, activity tracker, statistics dashboard, goal tracking, recommendations, CSV/PDF export, and an admin panel.

![Status](https://img.shields.io/badge/status-active-brightgreen) ![Python](https://img.shields.io/badge/python-3.10%2B-blue) ![Flask](https://img.shields.io/badge/flask-3.0-black)

---

## ✨ Features

- **Landing, Home, About, Services, FAQ, Blog, Privacy & Terms** — full marketing site
- **Carbon Calculator** — instant monthly CO2e estimate from electricity, transport, flights, diet, and waste
- **Authentication** — register, login, logout, forgot/reset password (token-based, 1-hour expiry), change password, "remember me", session timeout
- **Activity Tracker** — log activities by category with automatic CO2 estimation, search, pagination, delete
- **Dashboard** — total / weekly / monthly totals, category pie chart, recent activities, anonymized leaderboard, active goals
- **Statistics** — 7-day bar chart, category doughnut chart, 6-month trend line chart (Chart.js)
- **Recommendations** — tips ranked by your largest emission category
- **Goals** — set CO2 reduction targets with deadlines and progress bars
- **Profile** — edit name/email/avatar, set a daily CO2 goal
- **Export** — download your activity history as CSV or a formatted PDF report
- **Admin Panel** — admin login, dashboard analytics, user management (promote/demote, activate/deactivate, delete), feedback inbox
- **Contact & Feedback forms** with server-side validation
- **Dark / Light mode** toggle (persisted in session)
- **Responsive, animated UI** — Bootstrap 5, glassmorphism cards, gradients, AOS scroll animations, Font Awesome icons
- **404 / 500 error pages**

## 🔒 Security

- Password hashing via Werkzeug (`generate_password_hash` / `check_password_hash`)
- CSRF protection on every form (Flask-WTF)
- SQL injection protection via SQLAlchemy ORM (parameterized queries — no raw SQL)
- Server-side input validation on all forms (WTForms validators)
- Secure, HTTP-only session cookies with a 30-minute idle timeout and optional "remember me"
- Role-based access control for the admin panel (`@login_required` + `@admin_required`)
- Centralized error handling (404 / 500) so stack traces are never shown to users

## 🧱 Tech Stack

| Layer      | Technology                                   |
|------------|-----------------------------------------------|
| Frontend   | HTML5, CSS3, JavaScript (ES6), Bootstrap 5, Chart.js, AOS, Font Awesome, Google Fonts |
| Backend    | Python 3, Flask, Jinja2                       |
| Database   | SQLite + SQLAlchemy ORM                       |
| Auth       | Flask-Login + Flask-WTF + Werkzeug security   |
| PDF export | ReportLab                                     |

## 📁 Project Structure

```
carbon_tracker/
├── app.py                 # Application factory + CLI commands (init-db, seed-db)
├── config.py               # Environment-based configuration
├── database.py              # SQLAlchemy / LoginManager / CSRF singletons
├── models.py                # User, Activity, Goal, Contact, Feedback, BlogPost
├── forms.py                 # All WTForms form classes + validation
├── routes.py                 # All application routes (Blueprint: "main")
├── carbon_calc.py            # Emission-factor calculation utilities
├── requirements.txt
├── .gitignore
├── README.md
├── instance/                 # SQLite database lives here (auto-created, git-ignored)
├── static/
│   ├── css/style.css         # Design system: gradients, glassmorphism, dark/light mode
│   ├── js/main.js            # Theme toggle, AOS init, password strength meter
│   ├── images/                # Static images
│   └── uploads/                # User-uploaded avatars (git-ignored)
└── templates/
    ├── base.html, dashboard_base.html
    ├── landing.html, home.html, about.html, services.html
    ├── calculator.html, faq.html, blog.html, blog_post.html
    ├── privacy.html, terms.html, contact.html, feedback.html
    ├── register.html, login.html, forgot_password.html, reset_password.html
    ├── dashboard.html, activities.html, statistics.html
    ├── recommendations.html, goals.html, profile.html, change_password.html
    ├── admin_login.html, admin_dashboard.html, admin_users.html, admin_feedback.html
    └── 404.html, 500.html
```

## 🚀 Getting Started

### 1. Clone / unzip the project

```bash
cd carbon_tracker
```

### 2. Create and activate a virtual environment

```bash
python3 -m venv venv

# macOS / Linux
source venv/bin/activate

# Windows
venv\Scripts\activate
```

### 3. Install dependencies

```bash
pip install -r requirements.txt
```

### 4. Set environment variables (optional but recommended)

Create a `.env` file (already git-ignored):

```
SECRET_KEY=replace-this-with-a-long-random-string
FLASK_ENV=development
```

### 5. Initialize the database

This creates `instance/carbon_tracker.db` with all tables:

```bash
flask --app app init-db
```

**Or**, initialize *and* seed an admin account + sample blog posts in one step:

```bash
flask --app app seed-db
```

This creates an admin login:
- **Email:** `admin@carbontracker.com`
- **Password:** `Admin@12345`

> ⚠️ Change this password immediately in a real deployment.

### 6. Run the development server

```bash
python app.py
```

Visit **http://localhost:5000** in your browser. The admin panel is at **/admin/login**.

### 7. Forgot-password links in development

By default `MAIL_SUPPRESS_SEND = True`, so password-reset links are **printed to the server console/log** instead of being emailed. Copy the link from the terminal to test the reset flow, or wire up a real mail provider (e.g. Flask-Mail + SMTP/SendGrid) for production.

---

## 🗄️ Database Notes

- Default database: SQLite at `instance/carbon_tracker.db`.
- To use PostgreSQL/MySQL in production, set the `DATABASE_URL` environment variable, e.g.:
  ```
  DATABASE_URL=postgresql://user:password@host:5432/carbon_tracker
  ```
  and add the appropriate driver (`psycopg2-binary` or `pymysql`) to `requirements.txt`.

## 📊 Emission Factors

`carbon_calc.py` documents every emission factor used (kg CO2e per kWh, per km, per flight-hour, per kg of waste, etc.). These are approximate global averages meant for personal awareness — adjust them for your region/use case if higher accuracy is needed.

---

## ☁️ Deployment

### GitHub

```bash
git init
git add .
git commit -m "Initial commit: Carbon Footprint Tracker"
git branch -M main
git remote add origin https://github.com/<your-username>/carbon-footprint-tracker.git
git push -u origin main
```

### Render

1. Push the repo to GitHub.
2. On [render.com](https://render.com) → **New → Web Service** → connect your repo.
3. Build command: `pip install -r requirements.txt`
4. Start command: `gunicorn app:app`
5. Add environment variables `SECRET_KEY` and `FLASK_ENV=production`.
6. Deploy — Render provisions a public URL automatically.

### Railway

1. Push the repo to GitHub.
2. On [railway.app](https://railway.app) → **New Project → Deploy from GitHub repo**.
3. Railway auto-detects Python; set the start command to `gunicorn app:app` under Settings → Deploy.
4. Add environment variables `SECRET_KEY` and `FLASK_ENV=production` under Variables.
5. Deploy and open the generated domain.

### PythonAnywhere

1. Upload/clone the project into your PythonAnywhere account (Bash console: `git clone ...`).
2. Create a virtualenv and `pip install -r requirements.txt` inside it.
3. Go to the **Web** tab → **Add a new web app** → **Manual configuration (Flask)**.
4. Point the WSGI file's `application` import to `app.app` (from `app.py`, the `app` object is already the Flask app).
5. Set the virtualenv path and reload the web app.

> For any platform, remember to run `flask --app app init-db` (or `seed-db`) once after deployment to create the database tables.

---

## 📸 Screenshots

*(Add screenshots of the Landing page, Dashboard, Calculator, and Admin panel here once deployed.)*

```
docs/screenshots/landing.png
docs/screenshots/dashboard.png
docs/screenshots/calculator.png
docs/screenshots/admin.png
```

---

## 📄 License

This project is provided as-is for personal and educational use. Adapt freely for your own carbon-tracking application.
