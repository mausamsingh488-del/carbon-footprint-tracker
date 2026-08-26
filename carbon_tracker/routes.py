import csv
import io
import os
from datetime import datetime, date, timedelta
from functools import wraps

from flask import (
    Blueprint, render_template, redirect, url_for, flash, request,
    session, send_file, abort, current_app
)
from flask_login import (
    login_user, logout_user, login_required, current_user
)
from werkzeug.utils import secure_filename
from sqlalchemy import func

from database import db
from models import User, Activity, Goal, Contact, Feedback, BlogPost, CATEGORY_CHOICES
from forms import (
    RegisterForm, LoginForm, ForgotPasswordForm, ResetPasswordForm, ChangePasswordForm,
    ProfileForm, ActivityForm, GoalForm, CalculatorForm, ContactForm, FeedbackForm, AdminLoginForm
)
from carbon_calc import calculate_quick_footprint, estimate_activity_carbon, get_recommendations

main = Blueprint("main", __name__)


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------
def admin_required(f):
    @wraps(f)
    def wrapped(*args, **kwargs):
        if not current_user.is_authenticated or not current_user.is_admin:
            flash("Admin access required.", "danger")
            return redirect(url_for("main.admin_login"))
        return f(*args, **kwargs)
    return wrapped


def save_avatar(file_storage):
    filename = secure_filename(file_storage.filename)
    unique_name = f"{current_user.id}_{int(datetime.utcnow().timestamp())}_{filename}"
    path = os.path.join(current_app.config["UPLOAD_FOLDER"], unique_name)
    file_storage.save(path)
    return unique_name


# ---------------------------------------------------------------------------
# Public / marketing pages
# ---------------------------------------------------------------------------
@main.route("/")
def landing():
    stats = {
        "users": User.query.count() or 1240,
        "activities_logged": Activity.query.count() or 8600,
        "co2_saved": round(sum(a.carbon_kg for a in Activity.query.all()) * 0.15, 1) or 3120.5,
    }
    return render_template("landing.html", stats=stats)


@main.route("/home")
def home():
    return render_template("home.html")


@main.route("/about")
def about():
    return render_template("about.html")


@main.route("/services")
def services():
    return render_template("services.html")


@main.route("/faq")
def faq():
    return render_template("faq.html")


@main.route("/privacy-policy")
def privacy():
    return render_template("privacy.html")


@main.route("/terms-and-conditions")
def terms():
    return render_template("terms.html")


@main.route("/blog")
def blog():
    page = request.args.get("page", 1, type=int)
    posts = BlogPost.query.order_by(BlogPost.created_at.desc()).paginate(page=page, per_page=6, error_out=False)
    return render_template("blog.html", posts=posts)


@main.route("/blog/<slug>")
def blog_post(slug):
    post = BlogPost.query.filter_by(slug=slug).first_or_404()
    return render_template("blog_post.html", post=post)


@main.route("/contact", methods=["GET", "POST"])
def contact():
    form = ContactForm()
    if form.validate_on_submit():
        record = Contact(
            name=form.name.data.strip(),
            email=form.email.data.strip().lower(),
            subject=form.subject.data.strip(),
            message=form.message.data.strip(),
        )
        db.session.add(record)
        db.session.commit()
        flash("Thanks for reaching out! We'll get back to you soon.", "success")
        return redirect(url_for("main.contact"))
    return render_template("contact.html", form=form)


@main.route("/feedback", methods=["GET", "POST"])
def feedback():
    form = FeedbackForm()
    if current_user.is_authenticated and request.method == "GET":
        form.name.data = current_user.name
        form.email.data = current_user.email
    if form.validate_on_submit():
        record = Feedback(
            user_id=current_user.id if current_user.is_authenticated else None,
            name=form.name.data.strip(),
            email=form.email.data.strip().lower(),
            rating=int(form.rating.data),
            message=form.message.data.strip(),
        )
        db.session.add(record)
        db.session.commit()
        flash("Thank you for your feedback!", "success")
        return redirect(url_for("main.feedback"))
    return render_template("feedback.html", form=form)


# ---------------------------------------------------------------------------
# Carbon Calculator (works for guests and logged-in users)
# ---------------------------------------------------------------------------
@main.route("/calculator", methods=["GET", "POST"])
def calculator():
    form = CalculatorForm()
    breakdown, total, recommendations = None, None, None
    if form.validate_on_submit():
        breakdown, total = calculate_quick_footprint(
            form.electricity_kwh.data or 0,
            form.car_km.data or 0,
            form.bike_km.data or 0,
            form.flights_hours.data or 0,
            form.diet_type.data,
            form.waste_kg.data or 0,
        )
        recommendations = get_recommendations(breakdown)
    return render_template("calculator.html", form=form, breakdown=breakdown, total=total, recommendations=recommendations)


# ---------------------------------------------------------------------------
# Authentication
# ---------------------------------------------------------------------------
@main.route("/register", methods=["GET", "POST"])
def register():
    if current_user.is_authenticated:
        return redirect(url_for("main.dashboard"))
    form = RegisterForm()
    if form.validate_on_submit():
        user = User(name=form.name.data.strip(), email=form.email.data.strip().lower())
        user.set_password(form.password.data)
        db.session.add(user)
        db.session.commit()
        flash("Account created successfully! Please log in.", "success")
        return redirect(url_for("main.login"))
    return render_template("register.html", form=form)


@main.route("/login", methods=["GET", "POST"])
def login():
    if current_user.is_authenticated:
        return redirect(url_for("main.dashboard"))
    form = LoginForm()
    if form.validate_on_submit():
        user = User.query.filter_by(email=form.email.data.strip().lower()).first()
        if user and user.check_password(form.password.data):
            if not user.is_active_account:
                flash("Your account has been deactivated. Contact support.", "danger")
                return redirect(url_for("main.login"))
            session.permanent = True
            login_user(user, remember=form.remember.data)
            flash(f"Welcome back, {user.name}!", "success")
            next_page = request.args.get("next")
            return redirect(next_page or url_for("main.dashboard"))
        flash("Invalid email or password.", "danger")
    return render_template("login.html", form=form)


@main.route("/logout")
@login_required
def logout():
    logout_user()
    flash("You have been logged out.", "info")
    return redirect(url_for("main.landing"))


@main.route("/forgot-password", methods=["GET", "POST"])
def forgot_password():
    form = ForgotPasswordForm()
    if form.validate_on_submit():
        user = User.query.filter_by(email=form.email.data.strip().lower()).first()
        if user:
            token = user.generate_reset_token()
            db.session.commit()
            reset_link = url_for("main.reset_password", token=token, _external=True)
            # MAIL_SUPPRESS_SEND=True by default -> printed to server console
            current_app.logger.info(f"[Password Reset] Link for {user.email}: {reset_link}")
        flash("If that email exists in our system, a reset link has been sent.", "info")
        return redirect(url_for("main.login"))
    return render_template("forgot_password.html", form=form)


@main.route("/reset-password/<token>", methods=["GET", "POST"])
def reset_password(token):
    user = User.query.filter_by(reset_token=token).first()
    if not user or not user.verify_reset_token(token):
        flash("That reset link is invalid or has expired.", "danger")
        return redirect(url_for("main.forgot_password"))
    form = ResetPasswordForm()
    if form.validate_on_submit():
        user.set_password(form.password.data)
        user.clear_reset_token()
        db.session.commit()
        flash("Your password has been reset. Please log in.", "success")
        return redirect(url_for("main.login"))
    return render_template("reset_password.html", form=form, token=token)


# ---------------------------------------------------------------------------
# Dashboard / core app (login required)
# ---------------------------------------------------------------------------
@main.route("/dashboard")
@login_required
def dashboard():
    today = date.today()
    week_ago = today - timedelta(days=7)
    month_start = today.replace(day=1)

    activities = Activity.query.filter_by(user_id=current_user.id).order_by(Activity.date.desc()).all()
    total_kg = sum(a.carbon_kg for a in activities)
    week_kg = sum(a.carbon_kg for a in activities if a.date >= week_ago)
    month_kg = sum(a.carbon_kg for a in activities if a.date >= month_start)

    by_category = {}
    for a in activities:
        by_category[a.category] = by_category.get(a.category, 0) + a.carbon_kg

    goals = Goal.query.filter_by(user_id=current_user.id, achieved=False).order_by(Goal.deadline).limit(3).all()

    leaderboard = (
        db.session.query(User.name, func.coalesce(func.sum(Activity.carbon_kg), 0).label("total"))
        .outerjoin(Activity, Activity.user_id == User.id)
        .group_by(User.id)
        .order_by("total")
        .limit(5)
        .all()
    )

    return render_template(
        "dashboard.html",
        total_kg=round(total_kg, 2),
        week_kg=round(week_kg, 2),
        month_kg=round(month_kg, 2),
        daily_goal=current_user.daily_goal_kg,
        by_category=by_category,
        recent_activities=activities[:5],
        goals=goals,
        leaderboard=leaderboard,
    )


@main.route("/activities", methods=["GET", "POST"])
@login_required
def activities():
    form = ActivityForm()
    if request.method == "GET":
        form.date.data = date.today()
    if form.validate_on_submit():
        carbon_kg = estimate_activity_carbon(form.category.data, form.quantity.data)
        record = Activity(
            user_id=current_user.id,
            category=form.category.data,
            description=form.description.data.strip(),
            quantity=form.quantity.data,
            unit=form.unit.data.strip(),
            carbon_kg=carbon_kg,
            date=form.date.data,
        )
        db.session.add(record)
        db.session.commit()
        flash(f"Activity logged — estimated {carbon_kg} kg CO2e.", "success")
        return redirect(url_for("main.activities"))

    page = request.args.get("page", 1, type=int)
    search = request.args.get("q", "").strip()
    query = Activity.query.filter_by(user_id=current_user.id)
    if search:
        query = query.filter(Activity.description.ilike(f"%{search}%"))
    pagination = query.order_by(Activity.date.desc()).paginate(page=page, per_page=8, error_out=False)

    return render_template("activities.html", form=form, pagination=pagination, search=search)


@main.route("/activities/delete/<int:activity_id>", methods=["POST"])
@login_required
def delete_activity(activity_id):
    activity = Activity.query.get_or_404(activity_id)
    if activity.user_id != current_user.id:
        abort(403)
    db.session.delete(activity)
    db.session.commit()
    flash("Activity deleted.", "info")
    return redirect(url_for("main.activities"))


@main.route("/statistics")
@login_required
def statistics():
    activities = Activity.query.filter_by(user_id=current_user.id).all()

    by_category = {}
    for a in activities:
        by_category[a.category] = round(by_category.get(a.category, 0) + a.carbon_kg, 2)

    by_month = {}
    for a in activities:
        key = a.date.strftime("%Y-%m")
        by_month[key] = round(by_month.get(key, 0) + a.carbon_kg, 2)
    sorted_months = dict(sorted(by_month.items())[-6:])

    today = date.today()
    weekly = {}
    for i in range(6, -1, -1):
        day = today - timedelta(days=i)
        weekly[day.strftime("%a %d")] = round(sum(a.carbon_kg for a in activities if a.date == day), 2)

    return render_template(
        "statistics.html",
        by_category=by_category,
        by_month=sorted_months,
        weekly=weekly,
    )


@main.route("/recommendations")
@login_required
def recommendations():
    activities = Activity.query.filter_by(user_id=current_user.id).all()
    by_category = {}
    for a in activities:
        label = dict(CATEGORY_CHOICES).get(a.category, a.category)
        by_category[label] = by_category.get(label, 0) + a.carbon_kg
    tips = get_recommendations(by_category)
    return render_template("recommendations.html", tips=tips, by_category=by_category)


@main.route("/goals", methods=["GET", "POST"])
@login_required
def goals():
    form = GoalForm()
    if form.validate_on_submit():
        record = Goal(
            user_id=current_user.id,
            title=form.title.data.strip(),
            target_kg=form.target_kg.data,
            deadline=form.deadline.data,
        )
        db.session.add(record)
        db.session.commit()
        flash("Goal created!", "success")
        return redirect(url_for("main.goals"))

    all_goals = Goal.query.filter_by(user_id=current_user.id).order_by(Goal.deadline).all()
    current_total = current_user.total_carbon()
    return render_template("goals.html", form=form, goals=all_goals, current_total=current_total)


@main.route("/goals/complete/<int:goal_id>", methods=["POST"])
@login_required
def complete_goal(goal_id):
    goal_obj = Goal.query.get_or_404(goal_id)
    if goal_obj.user_id != current_user.id:
        abort(403)
    goal_obj.achieved = True
    db.session.commit()
    flash("Goal marked as achieved. Great work!", "success")
    return redirect(url_for("main.goals"))


@main.route("/profile", methods=["GET", "POST"])
@login_required
def profile():
    form = ProfileForm(obj=current_user)
    if form.validate_on_submit():
        existing = User.query.filter(User.email == form.email.data.lower().strip(), User.id != current_user.id).first()
        if existing:
            flash("That email is already used by another account.", "danger")
        else:
            current_user.name = form.name.data.strip()
            current_user.email = form.email.data.strip().lower()
            current_user.daily_goal_kg = form.daily_goal_kg.data
            uploaded_file = form.avatar.data
            if uploaded_file and getattr(uploaded_file, "filename", ""):
                current_user.avatar = save_avatar(uploaded_file)
            db.session.commit()
            flash("Profile updated successfully.", "success")
            return redirect(url_for("main.profile"))
    return render_template("profile.html", form=form)


@main.route("/profile/change-password", methods=["GET", "POST"])
@login_required
def change_password():
    form = ChangePasswordForm()
    if form.validate_on_submit():
        if not current_user.check_password(form.current_password.data):
            flash("Current password is incorrect.", "danger")
        else:
            current_user.set_password(form.new_password.data)
            db.session.commit()
            flash("Password changed successfully.", "success")
            return redirect(url_for("main.profile"))
    return render_template("change_password.html", form=form)


# ---------------------------------------------------------------------------
# Exports
# ---------------------------------------------------------------------------
@main.route("/export/csv")
@login_required
def export_csv():
    activities = Activity.query.filter_by(user_id=current_user.id).order_by(Activity.date.desc()).all()
    output = io.StringIO()
    writer = csv.writer(output)
    writer.writerow(["Date", "Category", "Description", "Quantity", "Unit", "CO2 (kg)"])
    for a in activities:
        writer.writerow([a.date.isoformat(), a.category, a.description, a.quantity, a.unit, a.carbon_kg])
    mem = io.BytesIO(output.getvalue().encode("utf-8"))
    output.close()
    return send_file(
        mem, mimetype="text/csv", as_attachment=True,
        download_name=f"carbon_activities_{date.today().isoformat()}.csv",
    )


@main.route("/export/pdf")
@login_required
def export_pdf():
    from reportlab.lib.pagesizes import A4
    from reportlab.lib import colors
    from reportlab.platypus import SimpleDocTemplate, Table, TableStyle, Paragraph, Spacer
    from reportlab.lib.styles import getSampleStyleSheet

    activities = Activity.query.filter_by(user_id=current_user.id).order_by(Activity.date.desc()).all()
    buffer = io.BytesIO()
    doc = SimpleDocTemplate(buffer, pagesize=A4)
    styles = getSampleStyleSheet()
    elements = [
        Paragraph("Carbon Footprint Tracker — Activity Report", styles["Title"]),
        Paragraph(f"User: {current_user.name} ({current_user.email})", styles["Normal"]),
        Paragraph(f"Generated: {datetime.utcnow().strftime('%Y-%m-%d %H:%M UTC')}", styles["Normal"]),
        Spacer(1, 16),
    ]

    data = [["Date", "Category", "Description", "Qty", "Unit", "CO2 (kg)"]]
    total = 0
    for a in activities:
        data.append([a.date.isoformat(), a.category, a.description, str(a.quantity), a.unit, f"{a.carbon_kg:.2f}"])
        total += a.carbon_kg
    data.append(["", "", "", "", "Total:", f"{total:.2f} kg"])

    table = Table(data, repeatRows=1)
    table.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#0f9d58")),
        ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
        ("FONTSIZE", (0, 0), (-1, -1), 9),
        ("GRID", (0, 0), (-1, -2), 0.5, colors.grey),
        ("FONTNAME", (0, -1), (-1, -1), "Helvetica-Bold"),
    ]))
    elements.append(table)
    doc.build(elements)
    buffer.seek(0)
    return send_file(
        buffer, mimetype="application/pdf", as_attachment=True,
        download_name=f"carbon_report_{date.today().isoformat()}.pdf",
    )


# ---------------------------------------------------------------------------
# Admin
# ---------------------------------------------------------------------------
@main.route("/admin/login", methods=["GET", "POST"])
def admin_login():
    if current_user.is_authenticated and current_user.is_admin:
        return redirect(url_for("main.admin_dashboard"))
    form = AdminLoginForm()
    if form.validate_on_submit():
        user = User.query.filter_by(email=form.email.data.strip().lower(), is_admin=True).first()
        if user and user.check_password(form.password.data):
            login_user(user)
            flash("Welcome to the admin panel.", "success")
            return redirect(url_for("main.admin_dashboard"))
        flash("Invalid admin credentials.", "danger")
    return render_template("admin_login.html", form=form)


@main.route("/admin/dashboard")
@login_required
@admin_required
def admin_dashboard():
    total_users = User.query.count()
    total_activities = Activity.query.count()
    total_co2 = round(sum(a.carbon_kg for a in Activity.query.all()), 2)
    recent_feedback = Feedback.query.order_by(Feedback.created_at.desc()).limit(5).all()
    recent_contacts = Contact.query.order_by(Contact.created_at.desc()).limit(5).all()
    return render_template(
        "admin_dashboard.html",
        total_users=total_users,
        total_activities=total_activities,
        total_co2=total_co2,
        recent_feedback=recent_feedback,
        recent_contacts=recent_contacts,
    )


@main.route("/admin/users")
@login_required
@admin_required
def admin_users():
    page = request.args.get("page", 1, type=int)
    search = request.args.get("q", "").strip()
    query = User.query
    if search:
        query = query.filter(User.name.ilike(f"%{search}%") | User.email.ilike(f"%{search}%"))
    pagination = query.order_by(User.created_at.desc()).paginate(page=page, per_page=10, error_out=False)
    return render_template("admin_users.html", pagination=pagination, search=search)


@main.route("/admin/users/toggle-admin/<int:user_id>", methods=["POST"])
@login_required
@admin_required
def admin_toggle_admin(user_id):
    user = User.query.get_or_404(user_id)
    if user.id == current_user.id:
        flash("You can't change your own admin status.", "warning")
    else:
        user.is_admin = not user.is_admin
        db.session.commit()
        flash(f"{user.name} is now {'an admin' if user.is_admin else 'a regular user'}.", "success")
    return redirect(url_for("main.admin_users"))


@main.route("/admin/users/toggle-active/<int:user_id>", methods=["POST"])
@login_required
@admin_required
def admin_toggle_active(user_id):
    user = User.query.get_or_404(user_id)
    if user.id == current_user.id:
        flash("You can't deactivate your own account.", "warning")
    else:
        user.is_active_account = not user.is_active_account
        db.session.commit()
        flash(f"{user.name} has been {'activated' if user.is_active_account else 'deactivated'}.", "success")
    return redirect(url_for("main.admin_users"))


@main.route("/admin/users/delete/<int:user_id>", methods=["POST"])
@login_required
@admin_required
def admin_delete_user(user_id):
    user = User.query.get_or_404(user_id)
    if user.id == current_user.id:
        flash("You can't delete your own account.", "warning")
    else:
        db.session.delete(user)
        db.session.commit()
        flash("User deleted.", "info")
    return redirect(url_for("main.admin_users"))


@main.route("/admin/feedback")
@login_required
@admin_required
def admin_feedback():
    page = request.args.get("page", 1, type=int)
    pagination = Feedback.query.order_by(Feedback.created_at.desc()).paginate(page=page, per_page=10, error_out=False)
    return render_template("admin_feedback.html", pagination=pagination)


# ---------------------------------------------------------------------------
# Dark / light mode toggle (stored in session)
# ---------------------------------------------------------------------------
@main.route("/toggle-theme", methods=["POST"])
def toggle_theme():
    session["theme"] = "dark" if session.get("theme", "light") == "light" else "light"
    return {"theme": session["theme"]}


# ---------------------------------------------------------------------------
# Error handlers (registered in app.py)
# ---------------------------------------------------------------------------
def not_found_error(error):
    return render_template("404.html"), 404


def internal_error(error):
    db.session.rollback()
    return render_template("500.html"), 500



